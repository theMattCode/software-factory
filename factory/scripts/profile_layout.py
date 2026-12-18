"""Private Laufverzeichnisse nach unabhängiger Zugriffsfreigabe durch die Steuerung."""

import fcntl
import hashlib
import os
import re
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Literal

from broker_access import Scope, _valid
from broker_storage import identity, open_directory, publish_message, read_message

_DIRECTORIES = ("records", "journal", "cache", "temporary")
_SETUP = Lock()


def _child(stack: ExitStack, parent: int, name: str, *, create: bool = False) -> int:
    if create:
        os.mkdir(name, 0o700, dir_fd=parent)
        os.fsync(parent)
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    stack.callback(os.close, fd)
    identity(fd)
    return fd


def _ancestor(stack: ExitStack, parent: int, name: str, *, allow_create: bool) -> int:
    if allow_create:
        try:
            os.mkdir(name, 0o700, dir_fd=parent)
        except FileExistsError:
            pass  # Auch andere Läufe können denselben Vorfahren benötigen.
        else:
            os.fsync(parent)
    return _child(stack, parent, name)


def _directories(parent: int, *, create: bool) -> dict[str, str]:
    with ExitStack() as stack:
        return {name: identity(_child(stack, parent, name, create=create)) for name in _DIRECTORIES}


class LayoutError(Exception):
    """Unsichere oder nicht eindeutig erreichbare Ablage."""


@dataclass(frozen=True, slots=True)
class RunPaths:
    records: Path
    journal: Path
    lock: Path
    cache: Path
    temporary: Path
    lock_id: str
    run_id: str
    directories: dict[str, str]

    def check_lock(self, fd: int) -> None:
        if identity(fd, lock=True) != self.lock_id:
            raise LayoutError("Laufsperre ausgetauscht.")

    def validate_locked(self) -> None:
        """Unter der Laufsperre auch bei geteiltem Schreiber die Zuordnung prüfen."""
        with ExitStack() as stack:
            parent = open_directory(self.lock.parent)
            stack.callback(os.close, parent)
            lock = os.open(self.lock.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
            stack.callback(os.close, lock)
            if (identity(parent) != self.run_id or identity(lock, lock=True) != self.lock_id
                    or _directories(parent, create=False) != self.directories):
                raise LayoutError("Laufablage ausgetauscht.")


class ProfileLayout:
    def __init__(self, root: Path):
        self._root = root

    def for_run(self, scope: Scope) -> RunPaths:
        """Interner Einrichtungshelfer. Produktive Aufrufe trennen Anlage und Öffnung."""
        paths = self._layout(scope, "ensure")
        with ExitStack() as stack:
            parent = open_directory(paths.lock.parent)
            stack.callback(os.close, parent)
            fd = os.open(paths.lock.name, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            stack.callback(os.close, fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            paths.check_lock(fd)
            paths.validate_locked()
        return paths

    def initialize(self, scope: Scope) -> None:
        self._layout(scope, "new")

    def prepare_lock(self, scope: Scope) -> RunPaths:
        return self._layout(scope, "existing")

    def _layout(self, scope: Scope, mode: Literal["new", "existing", "ensure"]) -> RunPaths:
        if not _valid(scope) or scope.run is None or not re.fullmatch("[0-9a-f]{32}", scope.run):
            raise LayoutError("Ungültige Laufzuordnung.")
        try:
            # Nur die kurze Einrichtung serialisieren, niemals auf eine Laufsperre warten.
            with _SETUP, ExitStack() as stack:
                return self._prepare(stack, scope, mode)
        except (OSError, ValueError):
            raise LayoutError("Laufablage nicht verfügbar.") from None

    def _prepare(self, stack: ExitStack, scope: Scope, mode: str) -> RunPaths:
        parts = (scope.profile, scope.host, str(scope.repo_id), scope.run)
        base = self._root.joinpath(*parts)
        key = hashlib.sha256("/".join(parts).encode("ascii")).hexdigest()
        marker = f".layout-{key}"
        root = open_directory(self._root)
        stack.callback(os.close, root)
        identities = {"root": identity(root)}

        # Dauerhaft und außerhalb der Profilablage reservieren. Selbst eine
        # unterbrochene Anlage hinterlässt die Reservierung für den Abgleich.
        try:
            proof = _child(stack, root, marker)
        except FileNotFoundError:
            if mode == "existing":
                raise
            proof = _child(stack, root, marker, create=True)
            saved = None
        else:
            if mode == "new":
                raise LayoutError("Laufkennung bereits vergeben.")
            saved = read_message(proof, "identity.json", profile=scope.profile)
            # Auch gemeinsam verschobene Nachweise und Laufverzeichnisse erkennen.
            if saved.keys() != {"binding", "ids", "directories"} or saved["binding"] != key:
                raise LayoutError("Laufbindung nicht bestätigt.")

        identities["proof"] = identity(proof)
        profile = _ancestor(stack, root, scope.profile, allow_create=saved is None)
        identities["profile"] = identity(profile)
        host = _ancestor(stack, profile, scope.host, allow_create=saved is None)
        repo = _ancestor(stack, host, str(scope.repo_id), allow_create=saved is None)
        # Ein existierender Lauf ohne Nachweis ist kein neuer Lauf.
        fd = _child(stack, repo, scope.run, create=saved is None)
        identities.update(host=identity(host), repository=identity(repo), run=identity(fd))

        flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
        if saved is None:
            flags |= os.O_CREAT | os.O_EXCL
        lock = os.open("run.lock", flags, 0o600, dir_fd=fd)
        stack.callback(os.close, lock)
        identities["lock"] = identity(lock, lock=True)
        if saved is None:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            directories = _directories(fd, create=True)
            os.fsync(fd)
            proof_data = {"binding": key, "ids": identities, "directories": directories}
            publish_message(proof, "identity.json", proof_data, profile=scope.profile)
        else:
            if saved["ids"] != identities:
                raise LayoutError("Laufzuordnung nicht bestätigt.")
            directories = saved["directories"]
            if type(directories) is not dict or directories.keys() != set(_DIRECTORIES):
                raise LayoutError("Unvollständige Laufzuordnung.")

        return RunPaths(base / "records", base / "journal", base / "run.lock",
                        base / "cache", base / "temporary", identities["lock"], identities["run"], directories)
