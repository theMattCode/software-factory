"""Kurzsperren der lokalen Steuerung für Profilindex und Projektvergabe."""

import errno
import fcntl
import os
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Callable, Iterator, TypeVar

from broker_access import Evidence, Scope, verify_access
from broker_storage import identity, open_directory

Result = TypeVar("Result")


class IndexErrorBase(Exception):
    """Die Zuordnung der Kurzsperren ist nicht gesichert."""


class IndexBusy(IndexErrorBase):
    """Ein anderer Zugriff hält mindestens eine benötigte Kurzsperre."""


@contextmanager
def _storage() -> Iterator[None]:
    """Nur Fehler der Ablage übersetzen, keine Fehler der Auftragsfunktionen."""
    try:
        yield
    except (OSError, ValueError):
        raise IndexErrorBase("Indexsperre nicht bestätigt.") from None


def _close(fd: int) -> None:
    with _storage():
        os.close(fd)


def _confirm(fd: int, expected: str | None, *, lock: bool = False) -> None:
    if type(expected) is not str or identity(fd, lock=lock) != expected:
        raise IndexErrorBase("Indexzuordnung nicht bestätigt.")


class IndexAccess:
    """Der Host stellt die geschützte Ablage und unabhängige Identitäten bereit."""

    def __init__(self, root: Path, root_id: str, lock_ids: dict[str, str],
                 verify_native: Callable[[Evidence, Scope], bool]):
        self._root = root
        self._root_id = root_id
        self._ids = lock_ids.copy() if type(lock_ids) is dict else {}
        self._verify_native = verify_native

    def _acquire(self, stack: ExitStack, scope: Scope, kind: str) -> Callable[[], None]:
        root = open_directory(self._root)
        stack.callback(_close, root)
        _confirm(root, self._root_id)
        opened = {"": root}
        locks = set()

        def child(parent: str, name: str, *, lock: bool = False) -> str:
            key = f"{parent}/{name}" if parent else name
            flags = os.O_RDWR | os.O_NONBLOCK if lock else os.O_RDONLY | os.O_DIRECTORY
            fd = os.open(name, flags | os.O_NOFOLLOW, dir_fd=opened[parent])
            stack.callback(_close, fd)
            _confirm(fd, self._ids.get(key), lock=lock)
            opened[key] = fd
            return key

        def acquire(parent: str, name: str) -> None:
            key = child(parent, name, lock=True)
            locks.add(key)
            try:
                fcntl.flock(opened[key], fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                if exc.errno == errno.EWOULDBLOCK:
                    raise IndexBusy("Indexsperre belegt.") from None
                raise

        profile = child("", scope.profile)
        if kind in ("profile", "both"):
            acquire(profile, "index.lock")
        if kind in ("project", "both"):
            projects = child(profile, "projects")
            host = child(projects, scope.host)
            project = child(host, str(scope.repo_id))
            acquire(project, "allocation.lock")

        def validate() -> None:
            # Gehaltene Deskriptoren bleiben auch nach einem Pfadtausch gültig.
            # Darum vor jedem Schritt zusätzlich die Namensbindung prüfen.
            with _storage(), ExitStack() as current:
                base = open_directory(self._root)
                current.callback(_close, base)
                _confirm(base, self._root_id)
                for key, fd in opened.items():
                    if not key:
                        continue
                    parent, _, name = key.rpartition("/")
                    info = os.stat(name, dir_fd=opened[parent], follow_symlinks=False)
                    if not os.path.samestat(info, os.fstat(fd)):
                        raise IndexErrorBase("Indexzuordnung geändert.")
                    _confirm(fd, self._ids.get(key), lock=key in locks)

        return validate

    def execute(self, scope: Scope, evidence: Evidence, *, kind: str,
                check: Callable[[Scope], bool], perform: Callable[[Scope], Result]) -> Result:
        """Die Steuerung wählt kind intern. check liest den Stand unter der Sperre
        frisch ein. Nach IndexBusy beginnt ein neuer Aufruf mit allen Prüfungen.
        """
        verify_access(scope, evidence, self._verify_native)
        if scope.action == "initialize" or type(kind) is not str or kind not in ("profile", "project", "both"):
            raise PermissionError("Indexzugriff verweigert.")
        with ExitStack() as stack:
            with _storage():
                validate = self._acquire(stack, scope, kind)
            verify_access(scope, evidence, self._verify_native)
            validate()
            try:
                checked = check(scope)
            except Exception:
                raise PermissionError("Indexprüfung fehlgeschlagen.") from None
            if checked is not True:
                raise PermissionError("Indexprüfung fehlgeschlagen.")
            verify_access(scope, evidence, self._verify_native)
            validate()
            try:
                return perform(scope)
            except Exception:
                raise RuntimeError("Indexaktion fehlgeschlagen.") from None
