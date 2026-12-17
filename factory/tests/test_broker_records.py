"""T-09: pre-sanitized records inside a host-isolated, locked root."""
from dataclasses import replace
from itertools import product
import json
import os

import pytest

from broker_access import Scope
from broker_records import RecordError, Records


SCOPE = Scope("core", "update", "github.com", 101, "ab" * 16, profile="itdesign")
ROLES = ("architecture", "security", "quality")
DOCUMENTS = [(kind, None) for kind in ("plan", "questions", "gate", "dossier", "checks")]
DOCUMENTS += list(product(("prompt", "raw", "review"), ROLES))


def files(root):
    return {path for path in root.rglob("*") if path.is_file()}


def test_project_run_revision_and_reviewer_remain_distinct_after_restart(tmp_path):
    store = Records(tmp_path, profile=SCOPE.profile)
    expected = []
    for repo, run, revision in product((101, 202), ("ab" * 16, "cd" * 16), (1, 2)):
        scope = replace(SCOPE, repo_id=repo, run=run)
        for kind, role in DOCUMENTS:
            text = f"Prüfung {repo}/{run}/{revision}/{kind}/{role}\n"
            store.put(scope, revision, kind, text, role=role)
            expected.append((scope, revision, kind, role, text))
    restarted = Records(tmp_path, profile=SCOPE.profile)
    for scope, revision, kind, role, text in expected:
        assert restarted.get(scope, revision, kind, role=role) == text
    assert len(files(tmp_path)) == len(expected)


def test_missing_record_never_falls_back_or_overwrites_existing_revision(tmp_path):
    store = Records(tmp_path, profile=SCOPE.profile)
    store.put(SCOPE, 1, "raw", "original", role="quality")
    with pytest.raises((RecordError, OSError)):
        Records(tmp_path, profile=SCOPE.profile).put(SCOPE, 1, "raw", "replacement", role="quality")
    for revision, role in ((2, "quality"), (1, "security")):
        with pytest.raises((RecordError, OSError)):
            store.get(SCOPE, revision, "raw", role=role)
    assert store.get(SCOPE, 1, "raw", role="quality") == "original"


@pytest.mark.parametrize("scope, revision, kind, role", [
    (replace(SCOPE, host="github.example"), 1, "review", "security"),
    (replace(SCOPE, repo_id=202), 1, "review", "security"),
    (replace(SCOPE, run="cd" * 16), 1, "review", "security"),
    (SCOPE, 2, "review", "security"),
    (SCOPE, 1, "raw", "security"),
    (SCOPE, 1, "review", "quality"),
])
def test_misplaced_valid_record_cannot_be_used(tmp_path, scope, revision, kind, role):
    store = Records(tmp_path, profile=SCOPE.profile)
    store.put(SCOPE, 1, "review", "expected", role="security")
    original, = files(tmp_path)
    store.put(scope, revision, kind, "different", role=role)
    other, = files(tmp_path) - {original}
    other.replace(original)
    with pytest.raises(RecordError):
        Records(tmp_path, profile=SCOPE.profile).get(SCOPE, 1, "review", role="security")


@pytest.mark.parametrize("scope, revision, kind, role", [
    (replace(SCOPE, host="../outside"), 1, "gate", None),
    (replace(SCOPE, repo_id=True), 1, "gate", None),
    (replace(SCOPE, run=None), 1, "gate", None),
    (replace(SCOPE, run="../outside"), 1, "gate", None),
    (SCOPE, True, "gate", None), (SCOPE, 0, "gate", None),
    (SCOPE, "../outside", "gate", None), (SCOPE, 1, "../outside", None),
    (SCOPE, 1, "unknown", None), (SCOPE, 1, "review", "../outside"),
    (SCOPE, 1, "review", "unknown"),
])
def test_invalid_coordinates_denied_for_both_operations(tmp_path, scope, revision, kind, role):
    root = tmp_path / "records"
    root.mkdir()
    store = Records(root, profile=SCOPE.profile)
    with pytest.raises(RecordError):
        store.put(scope, revision, kind, "unsafe", role=role)
    with pytest.raises(RecordError):
        store.get(scope, revision, kind, role=role)
    assert not files(tmp_path)


@pytest.mark.parametrize("bad", [b'\xff', b'{"version":1', b'{"version":2,', b'{"version":1,"version":1,'])
def test_record_requires_strict_utf8_versioned_envelope(tmp_path, bad):
    Records(tmp_path, profile=SCOPE.profile).put(SCOPE, 1, "plan", "Änderung")
    path, = files(tmp_path)
    envelope = json.loads(path.read_text(encoding="utf-8"))
    assert set(envelope) == {"version", "profile", "data"}
    assert envelope["profile"] == SCOPE.profile
    assert "profile" not in envelope["data"]
    assert type(envelope["version"]) is int and envelope["version"] == 1
    assert isinstance(envelope["data"], dict)
    if bad.endswith(b","):
        bad += b'"profile":"itdesign","data":' + json.dumps(envelope["data"]).encode() + b'}'
    assert_corrupt_record_blocked(tmp_path, path, bad)


def test_stored_record_rejects_t01_json_errors(tmp_path, corrupt_envelope):
    Records(tmp_path, profile=SCOPE.profile).put(SCOPE, 1, "plan", "Änderung")
    path, = files(tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))["data"]
    assert_corrupt_record_blocked(tmp_path, path, corrupt_envelope(data))


def assert_corrupt_record_blocked(tmp_path, path, bad):
    path.unlink()
    path.write_bytes(bad)
    with pytest.raises(RecordError):
        Records(tmp_path, profile=SCOPE.profile).get(SCOPE, 1, "plan")
    assert path.read_bytes() == bad
    assert files(tmp_path) == {path}


def test_symlink_cannot_supply_or_receive_records(tmp_path):
    root = tmp_path / "records"
    root.mkdir()
    Records(root, profile=SCOPE.profile).put(SCOPE, 1, "gate", "original")
    path, = files(root)
    target = path.rename(tmp_path / "outside")
    before = target.read_bytes()
    path.symlink_to(target)
    with pytest.raises((RecordError, OSError)):
        Records(root, profile=SCOPE.profile).get(SCOPE, 1, "gate")
    with pytest.raises((RecordError, OSError)):
        Records(root, profile=SCOPE.profile).put(SCOPE, 1, "gate", "changed")
    assert path.is_symlink() and target.read_bytes() == before


def test_failed_dossier_write_is_visible_and_retains_prior_records(tmp_path, monkeypatch):
    store = Records(tmp_path, profile=SCOPE.profile)
    store.put(SCOPE, 1, "checks", "failed")

    def fail_sync(fd):
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", fail_sync)
        with pytest.raises((RecordError, OSError)):
            store.put(SCOPE, 1, "dossier", "incomplete")
    restarted = Records(tmp_path, profile=SCOPE.profile)
    assert restarted.get(SCOPE, 1, "checks") == "failed"
    with pytest.raises((RecordError, OSError)):
        restarted.get(SCOPE, 1, "dossier")
