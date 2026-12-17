"""Ereignisse eines Laufs im bereits isolierten, exklusiv gesperrten Verzeichnis."""

import json
import os
import re
import secrets
import stat
from datetime import datetime
from pathlib import Path
from threading import Lock

from factory_json import VERSION, decode_message

_FIELDS = {"run_ref", "type", "timestamp", "result", "reason"}
_TYPES = {"allocation", "boundary", "gate", "network_decision", "publication_decision", "publication"}
_REASONS = {"pending": "started", "success": "ok", "denied": "policy", "failure": "io"}
_REF = re.compile(r"[0-9a-f]{32}")
_UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


class JournalError(Exception):
    """Der Host muss weitere Änderungen bis zum Abgleich verhindern."""


def _validate(event: dict, run_ref: str | None) -> None:
    if (event.keys() != _FIELDS
            or any(type(k) is not str or type(v) is not str for k, v in event.items())
            or not _REF.fullmatch(event["run_ref"])
            or (run_ref is not None and event["run_ref"] != run_ref)
            or event["type"] not in _TYPES
            or _REASONS.get(event["result"]) != event["reason"]
            or not _UTC.fullmatch(event["timestamp"])):
        raise ValueError
    datetime.strptime(event["timestamp"], "%Y-%m-%dT%H:%M:%SZ")


def _name(number: int) -> str:
    return f"{number:020d}.json"


def _read(directory: int, name: str) -> dict:
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError
        with os.fdopen(fd, "rb", closefd=False) as stream:
            return decode_message(stream.read())
    finally:
        os.close(fd)


def _publish(directory: int, name: str, payload: bytes) -> None:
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


class Journal:
    def __init__(self, directory: Path):
        self._mutex = Lock()
        self._count: int | None = None
        self._run_ref: str | None = None
        try:
            self._directory = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except OSError:
            raise JournalError("Journal nicht verfügbar.") from None

    def close(self) -> None:
        with self._mutex:
            self._count = None
            if self._directory >= 0:
                fd, self._directory = self._directory, -1
                try:
                    os.close(fd)
                except OSError:
                    raise JournalError("Journal konnte nicht geschlossen werden.") from None

    def check(self, *, expected_count: int | None = None,
              expected_run_ref: str | None = None) -> list[dict]:
        """Der integrierte Host muss beide Sollwerte unabhängig belegen."""
        with self._mutex:
            self._count = None
            if self._directory < 0:
                raise JournalError("Journal geschlossen.")
            try:
                if expected_run_ref is not None and (
                        type(expected_run_ref) is not str or not _REF.fullmatch(expected_run_ref)
                        or self._run_ref not in (None, expected_run_ref)):
                    raise ValueError
                run_ref = expected_run_ref or self._run_ref
                names = sorted(os.listdir(self._directory))
                if expected_count is not None and (
                        type(expected_count) is not int or len(names) != expected_count):
                    raise ValueError
                events = []
                for number, name in enumerate(names, 1):
                    if name != _name(number):
                        raise ValueError
                    event = _read(self._directory, name)
                    _validate(event, run_ref)
                    run_ref = event["run_ref"]
                    events.append(event)
            except (OSError, ValueError):
                raise JournalError("Journalprüfung fehlgeschlagen.") from None
            self._run_ref = run_ref
            self._count = len(events)
            return events

    def append(self, event: dict) -> None:
        with self._mutex:
            if self._count is None:
                raise JournalError("Journalprüfung erforderlich.")
            # Auch ein Abbruch direkt nach dem Verlinken sperrt weitere Schreibversuche.
            number, self._count = self._count + 1, None
            try:
                if type(event) is not dict:
                    raise ValueError
                event = event.copy()
                _validate(event, self._run_ref)
                names = sorted(os.listdir(self._directory))
                if len(names) != number - 1 or any(n != _name(i) for i, n in enumerate(names, 1)):
                    raise ValueError
                payload = json.dumps({"version": VERSION, "data": event}).encode("utf-8")
                _publish(self._directory, _name(number), payload)
            except (OSError, ValueError):
                raise JournalError("Journaleintrag nicht bestätigt.") from None
            self._run_ref = event["run_ref"]
            self._count = number
