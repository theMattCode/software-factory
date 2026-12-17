"""T-01, T-09: synthetic profile boundaries, separate from native acceptance."""
from dataclasses import replace
from unittest.mock import Mock, call

import pytest

from broker_access import Evidence, Scope, execute
from broker_journal import Journal, JournalError
from broker_lifecycle import BrokerLifecycle
from broker_records import RecordError, Records


PROFILES = ("itdesign", "themattcode")
SCOPE = Scope("cli", "update", "github.com", 101, "ab" * 16, profile="itdesign")
EVENT = dict(run_ref=SCOPE.run, type="allocation", timestamp="2026-12-17T14:00:00Z",
             result="success", reason="ok")


def proof(scope, recipient):
    return Evidence(scope.client, broker_verified=True, isolated=True, lock_held=True,
                    grant=scope, recipient=recipient, session="session-1")


def denied(scope, evidence, verify):
    check = Mock(return_value=True)
    perform = Mock()
    with pytest.raises(PermissionError):
        execute(scope, evidence, check, perform, verify_native=verify)
    check.assert_not_called()
    perform.assert_not_called()


@pytest.mark.parametrize("client", ["cli", "core", "service"])
@pytest.mark.parametrize("recipient", ["codex", "claude", "local", "service"])
@pytest.mark.parametrize("profile", PROFILES)
def test_verified_session_still_needs_authorized_client_and_profile(client, recipient, profile):
    scope = replace(SCOPE, client=client, profile=profile)
    evidence = proof(scope, recipient)
    verify = Mock(return_value=True)
    allowed = {
        "codex": client in ("cli", "core") and profile == "itdesign",
        "claude": client in ("cli", "core") and profile == "themattcode",
        "local": client in ("cli", "core"),
        "service": client == "service",
    }
    if not allowed[recipient]:
        denied(scope, evidence, verify)
        return
    perform = Mock()
    execute(scope, evidence, lambda: True, perform, verify_native=verify)
    assert verify.call_args_list == [call(evidence, scope)] * 2
    perform.assert_called_once_with(scope)


def test_matching_client_cannot_reuse_grant_for_another_profile():
    other = replace(SCOPE, profile="themattcode")
    denied(other, proof(SCOPE, "local"), Mock(return_value=True))
    denied(SCOPE, proof(other, "local"), Mock(return_value=True))


@pytest.mark.parametrize("profile", [None, "unknown", True])
def test_missing_or_invalid_profile_is_never_an_authorization(profile):
    scope = replace(SCOPE, profile=profile)
    denied(scope, proof(scope, "local"), Mock(return_value=True))


@pytest.mark.parametrize("store", [Journal, Records])
def test_no_implicit_store_profile(tmp_path, store):
    with pytest.raises(TypeError):
        store(tmp_path)
    for profile in (None, "unknown", True):
        with pytest.raises(ValueError):
            store(tmp_path / "not-present", profile=profile)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("change", [
    {"session": None}, {"session": ""}, {"recipient": "unknown"}, {"recipient": None},
])
def test_unbound_session_or_recipient_cannot_authorize(change):
    denied(SCOPE, replace(proof(SCOPE, "local"), **change), Mock(return_value=True))


@pytest.mark.parametrize("failure", [False, None, 1, "true", OSError("unavailable")])
def test_effective_rights_rechecked_before_every_journal_access(failure):
    evidence = proof(SCOPE, "codex")
    verify = Mock(side_effect=[True, True, failure])
    perform = Mock()
    execute(SCOPE, evidence, lambda: True, perform, verify_native=verify)
    perform.assert_called_once_with(SCOPE)
    denied(SCOPE, evidence, verify)
    assert verify.call_args_list == [call(evidence, SCOPE)] * 3


def test_native_verification_binds_live_session_and_recipient():
    original = proof(SCOPE, "codex")
    for changed in (replace(original, session="session-2"), replace(original, recipient="local")):
        verify = Mock(side_effect=lambda evidence, scope: evidence == original and scope == SCOPE)
        denied(SCOPE, changed, verify)
        verify.assert_called_once_with(changed, SCOPE)
    denied(SCOPE, original, None)


def test_profile_locks_are_independent_while_both_are_held(tmp_path):
    locks = [tmp_path / profile for profile in PROFILES]
    for path in locks:
        path.touch()
    first, second = [BrokerLifecycle(path, Mock()) for path in locks]
    with first.client():
        with second.client():
            for path in locks:
                opener = Mock()
                with pytest.raises(BlockingIOError):
                    with BrokerLifecycle(path, opener).client():
                        pytest.fail("profile already in use")
                opener.assert_not_called()
        with second.client():
            pass


@pytest.mark.parametrize("kind", ["record", "journal"])
def test_swapped_files_with_identical_coordinates_are_rejected_in_both_profiles(tmp_path, kind):
    paths = []
    for profile in PROFILES:
        directory = tmp_path / profile
        directory.mkdir()
        scope = replace(SCOPE, profile=profile)
        if kind == "record":
            records = Records(directory, profile=profile)
            records.put(scope, 1, "plan", "same text")
            assert records.get(scope, 1, "plan") == "same text"
        else:
            journal = Journal(directory, profile=profile)
            assert journal.check() == []
            journal.append(EVENT)
            assert journal.check() == [EVENT]
            journal.close()
        path, = (p for p in directory.rglob("*") if p.is_file())
        paths.append(path)

    left, right = paths
    temp = left.rename(tmp_path / "swap")
    right.rename(left)
    temp.rename(right)
    for profile, path in zip(PROFILES, paths):
        directory = tmp_path / profile
        before = path.read_bytes()
        if kind == "record":
            with pytest.raises(RecordError):
                Records(directory, profile=profile).get(replace(SCOPE, profile=profile), 1, "plan")
        else:
            journal = Journal(directory, profile=profile)
            with pytest.raises(JournalError):
                journal.check()
            with pytest.raises(JournalError):
                journal.append(EVENT)
            journal.close()
        assert path.read_bytes() == before


def test_record_access_cannot_override_store_profile(tmp_path):
    records = Records(tmp_path, profile="itdesign")
    foreign = replace(SCOPE, profile="themattcode")
    with pytest.raises(RecordError):
        records.put(foreign, 1, "plan", "wrong")
    records.put(SCOPE, 1, "plan", "own")
    with pytest.raises(RecordError):
        records.get(foreign, 1, "plan")
