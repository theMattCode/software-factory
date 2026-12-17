"""Interner Einstieg der lokalen Steuerung für eine geschützte Laufaktion."""

import os
from pathlib import Path
from threading import Lock
from typing import Callable, TypeVar
from weakref import WeakValueDictionary

from broker_access import Evidence, Scope, verify_access
from broker_journal import Journal, JournalError
from broker_lifecycle import BrokerLifecycle
from broker_records import Records
from profile_layout import LayoutError, ProfileLayout, RunPaths

Result = TypeVar("Result")


class _Run:
    def __init__(self, paths: RunPaths, profile: str):
        self.serial = Lock()
        self.lifetime = BrokerLifecycle(paths.lock, lambda: Journal(paths.journal, profile=profile))


_registry_lock = Lock()
_runs: WeakValueDictionary[tuple[int, Path], _Run] = WeakValueDictionary()


def _shared_run(paths: RunPaths, profile: str) -> _Run:
    # Die Registry hält keine Läufe am Leben. Nur die Zuordnung ist prozessweit gesperrt.
    key = (os.getpid(), paths.lock)
    with _registry_lock:
        run = _runs.get(key)
        if run is None:
            run = _Run(paths, profile)
            _runs[key] = run
        return run


class RunAccess:
    def __init__(self, root: Path, verify_native: Callable[[Evidence, Scope], bool]):
        self._layout = ProfileLayout(root)
        self._verify_native = verify_native

    def execute(self, scope: Scope, evidence: Evidence, *, expected_count: int,
                perform: Callable[[Scope, Records, Journal], Result]) -> Result:
        """Nur vertrauenswürdige interne Funktionen erhalten Akten und Journal."""
        if type(expected_count) is not int or expected_count < 0:
            raise ValueError("Unzulässiger Journal-Sollstand.")
        verify_access(scope, evidence, self._verify_native)
        try:
            paths = self._layout.for_run(scope)
            run = _shared_run(paths, scope.profile)
            # Die echte Betriebssystemsperre gilt für alle überlappenden Clients.
            # Abgleich und Aktion bleiben zusammen pro Lauf serialisiert.
            with run.lifetime.client() as journal, run.serial, run.lifetime.operation():
                verify_access(scope, evidence, self._verify_native)
                journal.check(expected_count=expected_count, expected_run_ref=scope.run)
                records = Records(paths.records, profile=scope.profile)
                verify_access(scope, evidence, self._verify_native)
                return perform(scope, records, journal)
        except (OSError, LayoutError, JournalError):
            raise PermissionError("Laufzugriff verweigert.") from None
