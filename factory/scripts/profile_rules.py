"""Profilvorschlag aus den verifizierten Zuordnungen des Vermittlers."""

import re
from dataclasses import dataclass

from workspace_target import Target, valid_host, valid_owner, valid_target

_ENGINES = {"themattcode": "claude", "itdesign": "codex"}


@dataclass(frozen=True, slots=True)
class Resolution:
    profile: str | None = None
    engine: str | None = None
    repo_profile: str | None = None
    org_profile: str | None = None


def _valid_rules(rules: dict, *, organization: bool) -> bool:
    if type(rules) is not dict:
        return False
    for key, profile in rules.items():
        if (type(key) is not tuple or len(key) != 2 or not valid_host(key[0])
                or type(profile) is not str or profile not in _ENGINES):
            return False
        if organization:
            if not valid_owner(key[1]):
                return False
        elif type(key[1]) is not int or key[1] <= 0:
            return False
    return True


def resolve_profile(target: Target, repos: dict, orgs: dict, *, run: str | None = None,
                    choice: tuple | None = None) -> Resolution:
    """Der Host belegt die Entscheidung zum aktuellen Konflikt. Keine Regel wird geändert."""
    if (not valid_target(target) or not _valid_rules(repos, organization=False)
            or not _valid_rules(orgs, organization=True)
            or (run is not None and (type(run) is not str or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", run)))):
        return Resolution()

    repo = repos.get((target.host, target.repo_id))
    org = orgs.get((target.host, target.owner))
    conflict = repo is not None and org is not None and repo != org
    if choice is not None:
        if (not conflict or run is None or type(choice) is not tuple or len(choice) != 4
                or type(choice[0]) is not str or type(choice[1]) is not str
                or type(choice[2]) is not int or type(choice[3]) is not str
                or choice[:3] != (run, target.host, target.repo_id) or choice[3] not in (repo, org)):
            return Resolution(repo_profile=repo, org_profile=org)
        profile = choice[3]
    elif conflict or not (repo or org):
        return Resolution(repo_profile=repo, org_profile=org)
    else:
        profile = repo or org
    return Resolution(profile, _ENGINES[profile], repo, org)
