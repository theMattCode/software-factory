"""T-02: isolated local mapping store after host-verified choices."""
from dataclasses import replace
import json

import pytest

from broker_mappings import MappingError, Mappings
from workspace_target import Target


TARGET = Target("github.com", 101, "acme", "frontend", "main", owner_type="Organization", owner_id=501)
SIBLING = replace(TARGET, repo_id=202, name="backend")
ERRORS = (MappingError, OSError)


def snapshot(root):
    return {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_repository_rule_survives_restart_and_rename_only_for_that_identity(tmp_path):
    store = Mappings(tmp_path)
    assert store.lookup(TARGET).profile is None
    store.add(TARGET, "repo", "themattcode")
    fresh = Mappings(tmp_path)
    result = fresh.lookup(replace(TARGET, name="renamed"))
    assert (result.profile, result.engine) == ("themattcode", "claude")
    assert fresh.lookup(replace(TARGET, repo_id=303, owner="other", owner_id=502)).profile is None
    assert fresh.lookup(replace(TARGET, host="github.example")).profile is None
    assert fresh.lookup(SIBLING).profile is None


def test_new_org_rule_can_cause_conflict_but_choice_never_rewrites_rules(tmp_path):
    store = Mappings(tmp_path)
    store.add(TARGET, "repo", "themattcode")
    store.add(SIBLING, "org", "itdesign")
    before = snapshot(tmp_path)
    fresh = Mappings(tmp_path)
    assert fresh.lookup(replace(SIBLING, repo_id=303, name="new")).engine == "codex"
    assert fresh.lookup(replace(SIBLING, host="github.example")).profile is None
    assert fresh.lookup(replace(SIBLING, owner="other", owner_id=502)).profile is None
    conflict = fresh.lookup(TARGET, run="run-1")
    assert conflict.profile is None and conflict.engine is None
    assert (conflict.repo_profile, conflict.org_profile) == ("themattcode", "itdesign")
    choice = ("run-1", TARGET.host, TARGET.repo_id, "itdesign")
    assert fresh.lookup(TARGET, run="run-1", choice=choice).profile == "itdesign"
    assert fresh.lookup(TARGET, run="run-2", choice=choice).profile is None
    assert Mappings(tmp_path).lookup(TARGET).profile is None
    with pytest.raises(ERRORS):
        fresh.add(TARGET, "repo", "itdesign")
    assert snapshot(tmp_path) == before


def test_persisted_org_rule_requires_same_verified_organization(tmp_path):
    Mappings(tmp_path).add(TARGET, "org", "itdesign")
    fresh = Mappings(tmp_path)
    assert fresh.lookup(replace(SIBLING, owner="renamed")).profile == "itdesign"
    assert fresh.lookup(replace(SIBLING, owner_id=502)).profile is None
    personal = replace(SIBLING, owner_type="User")
    assert fresh.lookup(personal).profile is None
    with pytest.raises(ERRORS):
        fresh.add(personal, "org", "itdesign")
    fresh.add(personal, "repo", "themattcode")
    assert Mappings(tmp_path).lookup(personal).profile == "themattcode"


def test_legacy_name_only_rule_cannot_authorize_current_owner(tmp_path):
    # Actual name and payload produced for acme by the pre-ID store at 9d14bfa.
    path = tmp_path / "499730f16d8a748d20e5f78cbf94ea06a9873488c6967d4b8a2308bd3586cf90.json"
    data = dict(scope="org", host="github.com", identity="acme", profile="itdesign")
    path.write_text(json.dumps({"version": 1, "data": data}), encoding="utf-8")
    before = snapshot(tmp_path)
    with pytest.raises(ERRORS):
        Mappings(tmp_path).lookup(TARGET)
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("existing, requested", [
    ("repo", "repo"), ("org", "org"), ("repo", "org"), ("org", "repo"),
])
def test_add_requires_missing_mapping(tmp_path, existing, requested):
    Mappings(tmp_path).add(TARGET, existing, "itdesign")
    before = snapshot(tmp_path)
    with pytest.raises(ERRORS):
        Mappings(tmp_path).add(TARGET, requested, "themattcode")
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("scope, profile", [("global", "itdesign"), ("repo", "unknown")])
def test_invalid_choice_creates_no_rule(tmp_path, scope, profile):
    with pytest.raises(ERRORS):
        Mappings(tmp_path).add(TARGET, scope, profile)
    assert Mappings(tmp_path).lookup(TARGET).profile is None


@pytest.mark.parametrize("damage", ["truncated", "version", "extra", "symlink"])
def test_untrusted_mapping_blocks_lookup_and_cannot_be_replaced(tmp_path, damage):
    root = tmp_path / "mappings"
    root.mkdir()
    Mappings(root).add(TARGET, "repo", "themattcode")
    path, = snapshot(root)
    envelope = json.loads(path.read_text(encoding="utf-8"))
    assert set(envelope) == {"version", "data"}
    assert type(envelope["version"]) is int and envelope["version"] == 1
    if damage == "symlink":
        path.symlink_to(path.rename(tmp_path / "outside"))
    else:
        path.unlink()
        if damage == "version":
            envelope["version"] = True
        if damage == "extra":
            envelope["data"]["override"] = "itdesign"
        path.write_text("{" if damage == "truncated" else json.dumps(envelope))
    before = snapshot(tmp_path)
    with pytest.raises(ERRORS):
        Mappings(root).lookup(TARGET)
    with pytest.raises(ERRORS):
        Mappings(root).add(TARGET, "repo", "itdesign")
    assert path.is_symlink() == (damage == "symlink")
    assert snapshot(tmp_path) == before
