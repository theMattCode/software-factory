"""Lebensdauer von Sperre und Journal innerhalb des isolierten Vermittlers."""

import fcntl
import os
import stat
from contextlib import ExitStack, contextmanager
from pathlib import Path
from threading import Lock
from typing import Callable, Iterator, Protocol


class Journal(Protocol):
    def close(self) -> None: ...


class BrokerLifecycle:
    """Der Host stellt eine stabile Sperrdatei im geschützten Verzeichnis bereit."""

    def __init__(self, lock_path: Path, open_journal: Callable[[], Journal]):
        self._lock_path = lock_path
        self._open_journal = open_journal
        self._mutex = Lock()
        self._clients = 0
        self._operations = 0
        self._resources = ExitStack()

    def _start(self) -> None:
        with ExitStack() as resources:
            fd = os.open(self._lock_path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
            # LIFO schließt das Journal vor der Sperrdatei, auch im Fehlerfall.
            resources.callback(os.close, fd)
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise OSError("Die Sperrdatei muss eine reguläre Datei sein.")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            resources.callback(self._open_journal().close)
            self._resources = resources.pop_all()

    def _close_if_idle(self) -> None:
        if not self._clients and not self._operations:
            self._resources.close()

    @contextmanager
    def client(self) -> Iterator[None]:
        with self._mutex:
            if not self._clients and not self._operations:
                self._start()
            self._clients += 1
        try:
            yield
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
