"""Interne Sicht auf einen aktuellen, vom Vermittler geprüften Datenbestand."""

_PROFILES = {"codex": "itdesign", "claude": "themattcode"}
_FIELDS = {
    "decision": ("project", "pr", "finding", "proposal", "reason"),
    "preview": ("preview",),
    "error": ("step", "cause", "status"),
    "version_conflict": ("step", "cause", "status"),
}


def _allowed(recipient: str, record: dict) -> bool:
    profile = record.get("profile")
    return recipient == "cli" or (type(profile) is str and profile == _PROFILES[recipient])


def _project(record: dict, kind: str) -> dict:
    if type(kind) is not str or kind not in _FIELDS:
        raise ValueError
    result = {}
    for key in _FIELDS[kind]:
        value = record.get(key)
        if key == "pr":
            if type(value) is not int or value <= 0:
                raise ValueError
        elif type(value) is not str:
            raise ValueError
        result[key] = value
    return result


def _view(recipient, decisions, *, available, broker_verified, count_reliable, detail=None) -> dict:
    if (available is not True or broker_verified is not True or count_reliable is not True
            or (type(decisions) is not list and type(decisions) is not tuple)):
        return {"local_error": True}
    if type(recipient) is not str or (recipient != "cli" and recipient not in _PROFILES):
        return {"total": len(decisions)}

    if any(type(row) is not dict for row in decisions):
        return {"local_error": True}
    try:
        if detail is not None:
            kind, record = detail
            if type(record) is not dict:
                return {"local_error": True}
            if _allowed(recipient, record):
                return {"detail": _project(record, kind)}
            # Auch bei gezielten Anfragen immer über den gesamten Bestand zählen.
            return {"other_count": sum(not _allowed(recipient, row) for row in decisions)}

        details = [_project(row, "decision") for row in decisions if _allowed(recipient, row)]
        if recipient == "cli":
            return {"details": details}
        return {"details": details, "other_count": len(decisions) - len(details)}
    except ValueError:
        return {"local_error": True}


def visible_decisions(recipient, decisions, *, available, broker_verified, count_reliable) -> dict:
    return _view(recipient, decisions, available=available, broker_verified=broker_verified,
                 count_reliable=count_reliable)


def visible_detail(recipient, decisions, kind, record, *, available, broker_verified, count_reliable) -> dict:
    return _view(recipient, decisions, available=available, broker_verified=broker_verified,
                 count_reliable=count_reliable, detail=(kind, record))
