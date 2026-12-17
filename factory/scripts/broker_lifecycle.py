"""Lebensdauer von Sperre und Journal für einen autorisierten Lauf."""

import fcntl
import os
import stat
from contextlib import ExitStack, contextmanager
from pathlib import Path
from threading import Lock
from typing import Callable, Generic, Iterator, Protocol, TypeVar

from broker_storage import open_directory


class Journal(Protocol):
    def close(self) -> None: ...


J = TypeVar("J", bound=Journal)


class BrokerLifecycle(Generic[J]):
    """Die lokale Steuerung stellt eine stabile Sperrdatei im geschützten Verzeichnis bereit."""

    def __init__(self, lock_path: Path, open_journal: Callable[[], J], *,
                 check_lock: Callable[[int], None] | None = None):
        self._check_lock = check_lock
        self._lock_path = lock_path
        self._open_journal = open_journal
        self._journal: J | None = None
        self._mutex = Lock()
        self._clients = 0
        self._operations = 0
        self._resources = ExitStack()

    def _start(self) -> None:
        with ExitStack() as resources:
            parent = open_directory(self._lock_path.parent)
            try:
                fd = os.open(self._lock_path.name, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            finally:
                os.close(parent)
            # LIFO schließt das Journal vor der Sperrdatei, auch im Fehlerfall.
            resources.callback(os.close, fd)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise OSError("Die Sperrdatei muss eine reguläre Datei sein.")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if self._check_lock is not None:
                self._check_lock(fd)
            self._journal = self._open_journal()
            resources.callback(self._journal.close)
            self._resources = resources.pop_all()

    def _close_if_idle(self) -> None:
        if not self._clients and not self._operations:
            self._journal = None
            self._resources.close()

    @contextmanager
    def client(self) -> Iterator[J]:
        with self._mutex:
            if not self._clients and not self._operations:
                self._start()
            self._clients += 1
            journal = self._journal
        try:
            yield journal
        finally:
            with self._mutex:
                self._clients -= 1
                self._close_if_idle()

    @contextmanager
    def operation(self) -> Iterator[None]:
        with self._mutex:
            if not self._clients:
                raise RuntimeError("Ein neuer Vorgang benötigt einen verbundenen Client.")
            self._operations += 1
        try:
            yield
        finally:
            with self._mutex:
                self._operations -= 1
                self._close_if_idle()
