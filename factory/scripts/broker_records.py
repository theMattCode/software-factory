"""Unveränderliche, von der Steuerung bereits bereinigte Akten je Projekt und Lauf."""

import hashlib
import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from broker_access import Scope, _valid
from broker_storage import identity, open_directory, publish_message, read_message
from factory_json import valid_profile

_SHARED = {"plan", "questions", "gate", "dossier", "checks"}
_REVIEW = {"prompt", "raw", "review"}
_ROLES = {"architecture", "security", "quality"}


class RecordError(Exception):
    """Der Zugriff auf die angeforderte Akte konnte nicht bestätigt werden."""


def _coordinates(scope: Scope, profile: str, revision: int, kind: str, role: str | None) -> dict:
    if (not _valid(scope) or scope.profile != profile or scope.run is None or not re.fullmatch("[0-9a-f]{32}", scope.run)
            or type(revision) is not int or revision <= 0 or type(kind) is not str
            or not ((kind in _SHARED and role is None)
                    or (kind in _REVIEW and type(role) is str and role in _ROLES))):
        raise RecordError("Ungültige Aktenzuordnung.")
    return dict(host=scope.host, repo_id=scope.repo_id, run=scope.run,
                revision=revision, kind=kind, role=role)


def _name(coordinates: dict) -> str:
    # Die Zuordnung bleibt im Dokument. Kein Eingabewert wird zum Pfadbestandteil.
    key = json.dumps(coordinates, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(key).hexdigest() + ".json"


class Records:
    """Die lokale Steuerung prüft Auftrag und Sperre vor jedem Zugriff."""

    def __init__(self, directory: Path, *, profile: str, directory_id: str | None = None):
        if not valid_profile(profile):
            raise ValueError("Ungültiges Profil.")
        self._profile = profile
        self._directory = directory
        self._directory_id = directory_id

    @contextmanager
    def _open(self) -> Iterator[int]:
        try:
            fd = open_directory(self._directory)
            try:
                if self._directory_id is not None and identity(fd) != self._directory_id:
                    raise RecordError("Aktenverzeichnis ausgetauscht.")
                yield fd
            finally:
                os.close(fd)
        except (OSError, ValueError):
            raise RecordError("Aktenzugriff fehlgeschlagen.") from None

    def put(self, scope: Scope, revision: int, kind: str, text: str, *, role: str | None = None) -> None:
        key = _coordinates(scope, self._profile, revision, kind, role)
        if type(text) is not str:
            raise RecordError("Ungültiger Akteninhalt.")
        with self._open() as directory:
            publish_message(directory, _name(key), {**key, "text": text}, profile=self._profile)

    def get(self, scope: Scope, revision: int, kind: str, *, role: str | None = None) -> str:
        key = _coordinates(scope, self._profile, revision, kind, role)
        with self._open() as directory:
            record = read_message(directory, _name(key), profile=self._profile)
        text = record.pop("text", None)
        if (type(text) is not str or record.keys() != key.keys()
                or any(type(record[k]) is not type(v) or record[k] != v for k, v in key.items())):
            raise RecordError("Akte stimmt nicht mit der Anfrage überein.")
        return text
