"""Private Laufverzeichnisse nach unabhängiger Zugriffsfreigabe durch die Steuerung."""

import os
import re
import stat
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

from broker_access import Scope, _valid
from broker_storage import open_directory


class LayoutError(Exception):
    """Unsichere oder nicht eindeutig erreichbare Ablage."""


@dataclass(frozen=True, slots=True)
class RunPaths:
    records: Path
    journal: Path
    lock: Path
    cache: Path
    temporary: Path


def _check(fd: int, *, lock: bool = False) -> None:
    info = os.fstat(fd)
    expected = stat.S_IFREG | 0o600 if lock else stat.S_IFDIR | 0o700
    if (info.st_uid != os.geteuid() or info.st_mode != expected
            or (lock and info.st_nlink != 1)):
        raise LayoutError("Unsichere Laufablage.")


def _child(stack: ExitStack, parent: int, name: str) -> int:
    try:
        os.mkdir(name, 0o700, dir_fd=parent)
    except FileExistsError:
        pass
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    stack.callback(os.close, fd)
    _check(fd)
    return fd


class ProfileLayout:
    def __init__(self, root: Path):
        self._root = root

    def for_run(self, scope: Scope) -> RunPaths:
        if not _valid(scope) or scope.run is None or not re.fullmatch("[0-9a-f]{32}", scope.run):
            raise LayoutError("Ungültige Laufzuordnung.")
        parts = (scope.profile, scope.host, str(scope.repo_id), scope.run)
        base = self._root.joinpath(*parts)
        try:
            with ExitStack() as stack:
                fd = open_directory(self._root)
                stack.callback(os.close, fd)
                _check(fd)
                for part in parts:
                    fd = _child(stack, fd, part)
                for name in ("records", "journal", "cache", "temporary"):
                    _child(stack, fd, name)
                # O_CREAT ohne O_TRUNC bewahrt die Sperrdatei für wartende Prozesse.
                flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
                lock = os.open("run.lock", flags, 0o600, dir_fd=fd)
                stack.callback(os.close, lock)
                _check(lock, lock=True)
        except (OSError, ValueError):
            raise LayoutError("Laufablage nicht verfügbar.") from None
        return RunPaths(base / "records", base / "journal", base / "run.lock",
                        base / "cache", base / "temporary")
