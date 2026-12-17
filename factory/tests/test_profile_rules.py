"""T-02 / ADR-0007: local rules on verified canonical targets only."""
from dataclasses import replace

import pytest

from profile_rules import resolve_profile
from workspace_target import Target


TARGET = Target("github.com", 101, "acme", "frontend", "stable", owner_type="Organization", owner_id=501)
REPO = (TARGET.host, TARGET.repo_id)
ORG = (TARGET.host, TARGET.owner_id)
REPOS = {REPO: "themattcode"}
ORGS = {ORG: "itdesign"}
CHOICE = ("run-1", *REPO, "themattcode")


def assert_stopped(result):
    assert result.profile is None and result.engine is None


@pytest.mark.parametrize("repos, orgs, profile, engine", [
    (REPOS, {}, "themattcode", "claude"),
    ({}, ORGS, "itdesign", "codex"),
    ({REPO: "itdesign"}, ORGS, "itdesign", "codex"),
])
def test_unambiguous_mapping_only(repos, orgs, profile, engine):
    result = resolve_profile(TARGET, repos, orgs)
    assert (result.profile, result.engine) == (profile, engine)


def test_no_default_even_with_template_profile_in_environment(monkeypatch):
    monkeypatch.setenv("FACTORY_PROFILE", "themattcode")
    assert_stopped(resolve_profile(TARGET, {}, {}))
    assert_stopped(resolve_profile(TARGET, {REPO: "unrecognized"}, {}))


def test_repo_identity_and_explicit_organization_scope():
    renamed = replace(TARGET, name="renamed")
    new_repo = replace(TARGET, repo_id=202)
    other_owner = replace(new_repo, owner="other", owner_id=502)
    other_host = replace(TARGET, host="github.example")
    assert resolve_profile(renamed, REPOS, {}).profile == "themattcode"
    assert_stopped(resolve_profile(new_repo, REPOS, {}))
    assert resolve_profile(new_repo, {}, ORGS).profile == "itdesign"
    assert_stopped(resolve_profile(other_owner, REPOS, ORGS))
    assert_stopped(resolve_profile(other_host, REPOS, ORGS))


def test_org_rule_follows_verified_id_only_and_never_personal_accounts():
    renamed = replace(TARGET, owner="renamed")
    assert resolve_profile(renamed, {}, ORGS).profile == "itdesign"
    assert_stopped(resolve_profile(replace(TARGET, owner_id=502), {}, ORGS))
    assert_stopped(resolve_profile(TARGET, {}, {(TARGET.host, TARGET.owner): "itdesign"}))
    personal = replace(TARGET, owner_type="User")
    assert_stopped(resolve_profile(personal, {}, ORGS))
    assert resolve_profile(personal, REPOS, ORGS).profile == "themattcode"


@pytest.mark.parametrize("change", [
    {"owner_type": None}, {"owner_type": "unknown"}, {"owner_id": None},
    {"owner_id": True}, {"owner_id": 0}, {"owner_id": "501"},
])
def test_unverified_owner_blocks_automatic_profile_even_with_repo_rule(change):
    target = replace(TARGET, **change)
    assert_stopped(resolve_profile(target, REPOS, {}))
    assert_stopped(resolve_profile(target, {}, ORGS))


@pytest.mark.parametrize("profile, engine", [("itdesign", "codex"), ("themattcode", "claude")])
def test_conflict_exposes_both_rules_and_choice_does_not_persist(profile, engine):
    repos, orgs = REPOS.copy(), ORGS.copy()
    conflict = resolve_profile(TARGET, repos, orgs, run="run-1")
    assert_stopped(conflict)
    assert (conflict.repo_profile, conflict.org_profile) == ("themattcode", "itdesign")
    choice = ("run-1", *REPO, profile)
    result = resolve_profile(TARGET, repos, orgs, run="run-1", choice=choice)
    assert (result.profile, result.engine) == (profile, engine)
    assert (repos, orgs) == (REPOS, ORGS)
    assert_stopped(resolve_profile(TARGET, repos, orgs, run="run-2"))


@pytest.mark.parametrize("choice", [
    CHOICE, ("run-2", "github.example", 101, "itdesign"),
    ("run-2", "github.com", 202, "itdesign"), ("run-2", *REPO, "unknown"),
])
def test_choice_cannot_cross_run_or_target(choice):
    assert_stopped(resolve_profile(TARGET, REPOS, ORGS, run="run-2", choice=choice))


@pytest.mark.parametrize("repos, orgs", [({}, {}), ({}, ORGS), (REPOS, {})])
def test_stale_choice_requires_a_current_conflict(repos, orgs):
    assert_stopped(resolve_profile(TARGET, repos, orgs, run="run-1", choice=CHOICE))
