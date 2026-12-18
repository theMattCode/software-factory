"""Neue, vom Host bestätigte Zuordnungen in der gesperrten Vermittlerablage."""

import hashlib
import os
import re
from abc import ABC, abstractmethod
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Iterator

from broker_storage import open_directory, publish_message, read_message
from profile_rules import Resolution, valid_rules, resolve_profile
from workspace_target import Target, valid_target


class MappingError(Exception):
    """Ohne eindeutigen Regelbestand darf keine Zuordnung erfolgen."""


def _name(scope: str, host: str, identity: int) -> str:
    # Die validierten Namen enthalten keine Zeilenumbrüche. Das Profil ist
    # absichtlich kein Schlüsselbestandteil, damit keine zweite Regel entsteht.
    key = f"{scope}\n{host}\n{identity}".encode("ascii")
    return hashlib.sha256(key).hexdigest() + ".json"


def _rules(fd: int) -> tuple[dict, dict]:
    repos, orgs = {}, {}
    for name in os.listdir(fd):
        if not re.fullmatch(r"[0-9a-f]{64}\.json", name):
            raise ValueError
        data = read_message(fd, name)
        if data.keys() != {"scope", "host", "identity", "profile"}:
            raise ValueError
        scope, host, identity = data["scope"], data["host"], data["identity"]
        if scope not in ("repo", "org") or type(identity) is not int:
            raise ValueError
        key = (host, identity)
        if type(host) is not str or not valid_rules({key: data["profile"]}):
            raise ValueError
        if name != _name(scope, host, identity):
            raise ValueError
        rules = repos if scope == "repo" else orgs
        rules[key] = data["profile"]
    return repos, orgs


class MappingAccess(ABC):
    """Regeln bei jedem Zugriff unter derselben Sperre lesen und auswerten."""

    @abstractmethod
    def _directory_fd(self) -> AbstractContextManager[int]:
        """Geprüftes Verzeichnis während der gesamten Operation offen halten."""

    @contextmanager
    def _open(self, target: Target) -> Iterator[tuple[int, dict, dict]]:
        if not valid_target(target):
            raise MappingError("Ungültiges Ziel.")
        try:
            with self._directory_fd() as fd:
                repos, orgs = _rules(fd)
                yield fd, repos, orgs
        except (ValueError, OSError):
            raise MappingError("Profilzuordnung nicht bestätigt.") from None

    def lookup(self, target: Target, *, run: str | None = None,
               choice: tuple | None = None) -> Resolution:
        with self._open(target) as (_, repos, orgs):
            return resolve_profile(target, repos, orgs, run=run, choice=choice)

    def add(self, target: Target, scope: str, profile: str) -> None:
        if type(scope) is not str or scope not in ("repo", "org"):
            raise MappingError("Ungültiger Geltungsbereich.")
        with self._open(target) as (fd, repos, orgs):
            organization = target.owner_type == "Organization"
            if scope == "org" and not organization:
                raise MappingError("Organisationsregel erfordert eine verifizierte Organisation.")
            if (target.host, target.repo_id) in repos or (organization and (target.host, target.owner_id) in orgs):
                raise MappingError("Für dieses Ziel besteht bereits eine Zuordnung.")
            identity = target.repo_id if scope == "repo" else target.owner_id
            if not valid_rules({(target.host, identity): profile}):
                raise MappingError("Ungültiges Profil.")
            data = dict(scope=scope, host=target.host, identity=identity, profile=profile)
            publish_message(fd, _name(scope, target.host, identity), data)


class Mappings(MappingAccess):
    """Der Host hält während jedes Zugriffs die exklusive Ablagesperre."""

    def __init__(self, directory: Path):
        self._directory = directory

    @contextmanager
    def _directory_fd(self) -> Iterator[int]:
        fd = open_directory(self._directory)
        try:
            yield fd
        finally:
            os.close(fd)
