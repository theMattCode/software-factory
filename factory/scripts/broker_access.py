"""Auftragsprüfung für Projektaktionen in der vertrauenswürdigen lokalen Steuerung."""

import re
from dataclasses import dataclass
from typing import Callable, TypeVar

from factory_json import valid_profile

Result = TypeVar("Result")
_CLIENTS = {"cli", "core", "service"}
_HOST_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")


@dataclass(frozen=True, slots=True, repr=False)
class Scope:
    client: str
    action: str
    host: str
    repo_id: int
    run: str | None
    profile: str


@dataclass(frozen=True, slots=True, repr=False)
class Evidence:
    """Nur die lokale Steuerung liefert diese unabhängig von der Anfrage geprüften Nachweise."""

    client: str | None
    broker_verified: bool
    isolated: bool
    lock_held: bool
    grant: Scope | None
    recipient: str
    session: str


def _identifier(value: object) -> bool:
    return type(value) is str and _IDENTIFIER.fullmatch(value) is not None


def _valid(scope: Scope | None) -> bool:
    return (
        type(scope) is Scope
        and type(scope.client) is str and scope.client in _CLIENTS
        and valid_profile(scope.profile) and _identifier(scope.action)
        and type(scope.host) is str and len(scope.host) <= 253
        and all(_HOST_LABEL.fullmatch(label) for label in scope.host.split("."))
        and type(scope.repo_id) is int and scope.repo_id > 0
        and (scope.run is None or _identifier(scope.run))
    )


def _allowed(recipient: str, scope: Scope) -> bool:
    if type(recipient) is not str:
        return False
    if scope.client == "service":
        return recipient == "service"
    return recipient == "local" or (recipient, scope.profile) in (
        ("codex", "itdesign"), ("claude", "themattcode"),
    )


def verify_access(scope: Scope, evidence: Evidence | None,
                  verify_native: Callable[[Evidence, Scope], bool]) -> None:
    """Aktuelle Identität und Rechte prüfen. Die Laufzeitsperre wird separat erworben."""
    if not (
        type(evidence) is Evidence
        and evidence.broker_verified is True
        and evidence.isolated is True
        and _valid(scope) and _valid(evidence.grant)
        and type(evidence.client) is str and evidence.client == scope.client
        and evidence.grant == scope
        and _identifier(evidence.session) and _allowed(evidence.recipient, scope)
        and callable(verify_native)
    ):
        raise PermissionError("Projektzugriff verweigert.")

    # Keine Wiederverwendung einer früheren Freigabe, auch nicht in derselben Sitzung.
    try:
        verified = verify_native(evidence, scope)
    except Exception:
        raise PermissionError("Projektzugriff verweigert.") from None
    if verified is not True:
        raise PermissionError("Projektzugriff verweigert.")


def execute(scope: Scope, evidence: Evidence | None, check: Callable[[], bool],
            perform: Callable[[Scope], Result], *,
            verify_native: Callable[[Evidence, Scope], bool]) -> Result:
    """Vor jeder Aktion Nachweise, exakte Auftragsbindung und Journal prüfen."""
    verify_access(scope, evidence, verify_native)
    if evidence.lock_held is not True:
        raise PermissionError("Projektzugriff verweigert.")
    try:
        checked = check()
    except Exception:
        raise PermissionError("Journalprüfung fehlgeschlagen.") from None
    if checked is not True:
        raise PermissionError("Journalprüfung fehlgeschlagen.")
    verify_access(scope, evidence, verify_native)
    try:
        return perform(scope)
    except Exception:
        raise RuntimeError("Projektaktion fehlgeschlagen.") from None
