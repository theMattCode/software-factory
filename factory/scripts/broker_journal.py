"""Ereignisse eines Laufs im profilgebundenen, exklusiv gesperrten Verzeichnis."""

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path
from threading import Lock

from broker_storage import identity, open_directory, open_slot, publish_message, read_message
from factory_json import valid_profile

_FIELDS = {"run_ref", "type", "timestamp", "result", "reason"}
_TYPES = {"allocation", "boundary", "gate", "network_decision", "publication_decision", "publication"}
_REASONS = {"pending": "started", "success": "ok", "denied": "policy", "failure": "io"}
_REF = re.compile(r"[0-9a-f]{32}")
_UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


class JournalError(Exception):
    """Die Steuerung muss weitere Änderungen bis zum Abgleich verhindern."""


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


class Journal:
    def __init__(self, directory: Path, *, profile: str, project: tuple[str, int] | None = None,
                 directory_id: str | None = None):
        if not valid_profile(profile):
            raise ValueError("Ungültiges Profil.")
        self._profile = profile
        self._project = project
        self._mutex = Lock()
        self._count: int | None = None
        self._run_ref: str | None = None
        try:
            self._directory = open_directory(directory)
            try:
                if directory_id is not None and identity(self._directory) != directory_id:
                    raise ValueError
            except BaseException:
                os.close(self._directory)
                raise
        except (OSError, ValueError):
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

    def _name(self, number: int, event: dict) -> str:
        # Nur eigenständige Journalprüfungen dürfen ohne Projekt arbeiten.
        if self._project is None:
            return f"{number:020d}.json"
        coordinates = [self._profile, *self._project, number, event]
        payload = json.dumps(coordinates, sort_keys=True, separators=(",", ":")).encode("ascii")
        return f"{number:020d}-{hashlib.sha256(payload).hexdigest()}.json"

    def _read(self, expected: int | None, run_ref: str | None) -> list[dict]:
        names = sorted(os.listdir(self._directory))
        if expected is not None and (type(expected) is not int or len(names) != expected):
            raise ValueError
        events = []
        for number, name in enumerate(names, 1):
            if self._project is None:
                if name != f"{number:020d}.json":
                    raise ValueError
                event = read_message(self._directory, name, profile=self._profile)
            else:
                if name != f"{number:020d}":
                    raise ValueError
                slot = open_slot(self._directory, name)
                try:
                    name, = os.listdir(slot)
                    if not re.fullmatch(r"[0-9]{20}-[0-9a-f]{64}\.json", name):
                        raise ValueError
                    event = read_message(slot, name, profile=self._profile)
                finally:
                    os.close(slot)
            _validate(event, run_ref)
            if name != self._name(number, event):
                raise ValueError
            run_ref = event["run_ref"]
            events.append(event)
        return events

    def check(self, *, expected_count: int | None = None,
              expected_run_ref: str | None = None) -> list[dict]:
        """Die Steuerung muss beide Sollwerte unabhängig belegen."""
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
                events = self._read(expected_count, run_ref)
                if events:
                    run_ref = events[0]["run_ref"]
            except (OSError, ValueError):
                raise JournalError("Journalprüfung fehlgeschlagen.") from None
            self._run_ref = run_ref
            self._count = len(events)
            return events

    def snapshot(self) -> list[dict]:
        """Nur den bereits abgeglichenen Stand lesen, nie eine Schreibsperre aufheben."""
        with self._mutex:
            if self._count is None:
                raise JournalError("Journalprüfung erforderlich.")
            try:
                return self._read(self._count, self._run_ref)
            except (OSError, ValueError):
                self._count = None
                raise JournalError("Journalprüfung fehlgeschlagen.") from None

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
                self._read(number - 1, self._run_ref)
                name = self._name(number, event)
                slot = f"{number:020d}" if self._project is not None else None
                publish_message(self._directory, name, event, profile=self._profile, slot=slot)
                if self._read(number, event["run_ref"])[-1] != event:
                    raise ValueError
            except (OSError, ValueError):
                raise JournalError("Journaleintrag nicht bestätigt.") from None
            self._run_ref = event["run_ref"]
            self._count = number
