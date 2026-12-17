"""Interner Einstieg der lokalen Steuerung für eine geschützte Laufaktion."""

import os
from contextlib import contextmanager
from pathlib import Path
from threading import Lock, current_thread
from typing import Callable, Iterator, TypeVar
from weakref import WeakValueDictionary

from broker_access import Evidence, Scope, _valid, verify_access
from broker_journal import Journal, JournalError
from broker_lifecycle import BrokerLifecycle
from broker_records import Records
from profile_layout import LayoutError, ProfileLayout, RunPaths

Result = TypeVar("Result")


class _Run:
    def __init__(self, paths: RunPaths, scope: Scope):
        def open_journal() -> Journal:
            paths.validate_locked()
            return Journal(paths.journal, profile=scope.profile, project=(scope.host, scope.repo_id),
                           directory_id=paths.directories["journal"])

        self.paths = paths
        self.serial = Lock()
        self.lifetime = BrokerLifecycle(paths.lock, open_journal, check_lock=paths.check_lock)


_registry_lock = Lock()
_runs: WeakValueDictionary[tuple[int, Path], _Run] = WeakValueDictionary()


def _shared_run(paths: RunPaths, scope: Scope) -> _Run:
    # Die Registry hält keine Läufe am Leben. Nur die Zuordnung ist prozessweit gesperrt.
    key = (os.getpid(), paths.lock)
    with _registry_lock:
        run = _runs.get(key)
        if run is None:
            run = _Run(paths, scope)
            _runs[key] = run
        elif paths != run.paths:
            raise LayoutError("Laufzuordnung geändert.")
        return run


class _Action:
    """Nur während des synchronen Aufrufs und nur auf dessen Thread gültig."""

    def __init__(self, scope: Scope, verify: Callable[[], None]):
        self.scope = scope
        self._verify = verify
        self._pid = os.getpid()
        self._thread = current_thread()
        self.active = True

    @contextmanager
    def access(self, scope: Scope) -> Iterator[None]:
        if (not self.active or self._pid != os.getpid() or self._thread is not current_thread()
                or not _valid(scope) or scope != self.scope):
            raise PermissionError("Laufzugriff verweigert.")
        try:
            self._verify()
            yield
        except BaseException:
            # Auch wenn die Aktion den Fehler selbst abfängt, bleibt der Zugriff gesperrt.
            self.active = False
            raise


class RecordView:
    def __init__(self, action: _Action, records: Records):
        self._action = action
        self._records = records

    def get(self, scope: Scope, revision: int, kind: str, *, role: str | None = None) -> str:
        with self._action.access(scope):
            return self._records.get(scope, revision, kind, role=role)

    def put(self, scope: Scope, revision: int, kind: str, text: str, *, role: str | None = None) -> None:
        with self._action.access(scope):
            self._records.put(scope, revision, kind, text, role=role)


class JournalView:
    def __init__(self, action: _Action, journal: Journal):
        self._action = action
        self._journal = journal

    def check(self) -> list[dict]:
        with self._action.access(self._action.scope):
            return self._journal.snapshot()

    def append(self, event: dict) -> None:
        with self._action.access(self._action.scope):
            self._journal.append(event)


class RunAccess:
    def __init__(self, root: Path, verify_native: Callable[[Evidence, Scope], bool]):
        self._layout = ProfileLayout(root)
        self._verify_native = verify_native

    def initialize(self, scope: Scope, evidence: Evidence) -> None:
        """Ausschließlich mit eigenem, von der Steuerung bestätigtem Einrichtungsauftrag."""
        verify_access(scope, evidence, self._verify_native)
        if scope.action != "initialize":
            raise PermissionError("Keine Freigabe zur Erstanlage.")
        try:
            self._layout.initialize(scope)
        except (OSError, LayoutError):
            raise PermissionError("Erstanlage verweigert.") from None

    def execute(self, scope: Scope, evidence: Evidence, *, expected_count: int,
                perform: Callable[[Scope, RecordView, JournalView], Result]) -> Result:
        """Nur vertrauenswürdige interne Funktionen erhalten Akten und Journal."""
        if type(expected_count) is not int or expected_count < 0:
            raise ValueError("Unzulässiger Journal-Sollstand.")

        def verify() -> None:
            verify_access(scope, evidence, self._verify_native)

        verify()
        if scope.action == "initialize":
            raise PermissionError("Einrichtungsauftrag ist keine Zugriffsfreigabe.")
        try:
            paths = self._layout.prepare_lock(scope)
            run = _shared_run(paths, scope)

            def verify_locked() -> None:
                verify()
                paths.validate_locked()

            # Die echte Betriebssystemsperre gilt für alle überlappenden Clients.
            # Abgleich und Aktion bleiben zusammen pro Lauf serialisiert.
            with run.lifetime.client() as journal, run.serial, run.lifetime.operation():
                verify_locked()
                journal.check(expected_count=expected_count, expected_run_ref=scope.run)
                records = Records(paths.records, profile=scope.profile,
                                  directory_id=paths.directories["records"])
                verify_locked()
                action = _Action(scope, verify_locked)
                try:
                    result = perform(scope, RecordView(action, records), JournalView(action, journal))
                    if not action.active:
                        raise PermissionError("Laufaktion unterbrochen.")
                    return result
                finally:
                    action.active = False
        except (OSError, LayoutError, JournalError):
            raise PermissionError("Laufzugriff verweigert.") from None
