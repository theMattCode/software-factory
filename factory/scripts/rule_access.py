"""Kurze Regelsperre der lokalen Steuerung für die vorab isolierte Ablage."""

import errno
import fcntl
import os
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Iterator

from broker_mappings import MappingAccess, MappingError
from broker_storage import identity, open_directory


class RuleBusy(MappingError):
    """Ein anderer Zugriff hält die Regelsperre."""


def _check(fd: int, expected: str, *, lock: bool = False) -> None:
    if type(expected) is not str or identity(fd, lock=lock) != expected:
        raise MappingError("Regelablage nicht bestätigt.")


class RuleAccess(MappingAccess):
    """Die Steuerung liefert die Identitäten unabhängig vom aktuellen Pfadbestand."""

    def __init__(self, root: Path, root_id: str, lock_id: str, directory_id: str):
        self._root = root
        self._root_id = root_id
        self._lock_id = lock_id
        self._directory_id = directory_id

    @contextmanager
    def _directory_fd(self) -> Iterator[int]:
        with ExitStack() as stack:
            root = open_directory(self._root)
            stack.callback(os.close, root)
            _check(root, self._root_id)

            lock = os.open("rules.lock", os.O_RDWR | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=root)
            stack.callback(os.close, lock)
            _check(lock, self._lock_id, lock=True)
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                if exc.errno == errno.EWOULDBLOCK:
                    raise RuleBusy("Regelsperre belegt.") from None
                raise

            # Erst unter der Sperre das Regelverzeichnis öffnen und bis zum
            # Abschluss des Lese- oder Schreibvorgangs denselben FD verwenden.
            directory = os.open("mappings", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=root)
            stack.callback(os.close, directory)
            _check(directory, self._directory_id)
            yield directory
