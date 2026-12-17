"""Gemeinsame Dateioperationen innerhalb der gesperrten lokalen Ablage."""

import json
import os
import secrets
import stat
from contextlib import ExitStack
from pathlib import Path

from factory_json import VERSION, decode_message, valid_profile


def open_directory(path: Path) -> int:
    """Jede Pfadkomponente ohne Symlink-Auflösung öffnen. Der Aufrufer schließt den FD."""
    if path.anchor != "/" or ".." in path.parts:
        raise ValueError
    with ExitStack() as parents:
        fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        for part in path.parts[1:]:
            parents.callback(os.close, fd)
            fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        return fd


def read_message(directory: int, name: str, *, profile: str | None = None) -> dict:
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError
        with os.fdopen(fd, "rb", closefd=False) as stream:
            return decode_message(stream.read(), profile=profile)
    finally:
        os.close(fd)


def publish_message(directory: int, name: str, data: dict, *, profile: str | None = None) -> None:
    envelope = {"version": VERSION, "data": data}
    if profile is not None:
        if not valid_profile(profile):
            raise ValueError
        envelope["profile"] = profile
    payload = json.dumps(envelope, ensure_ascii=False, allow_nan=False).encode("utf-8")
    temp = ".pending-" + secrets.token_hex(16)
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400, dir_fd=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        # Im selben Verzeichnis publizieren. Ein vorhandener Name bleibt unangetastet.
        os.link(temp, name, src_dir_fd=directory, dst_dir_fd=directory, follow_symlinks=False)
    finally:
        os.unlink(temp, dir_fd=directory)
    os.fsync(directory)
