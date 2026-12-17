"""T-01 / ADR-0019: project requests inside an already isolated host."""
from dataclasses import replace
from unittest.mock import Mock

import pytest

from broker_access import Evidence, Scope, execute


@pytest.fixture(params=["cli", "core", "service"])
def request_scope(request):
    return Scope(request.param, "update", "github.com", 101, "run-1", profile="itdesign")


def verified(scope):
    return Evidence(scope.client, broker_verified=True, isolated=True,
                    lock_held=True, grant=scope, session="session-1",
                    recipient="service" if scope.client == "service" else "local")


def native_allowed(evidence, scope):
    return True


def assert_denied(scope, evidence):
    check = Mock(return_value=True)
    perform = Mock()
    with pytest.raises(PermissionError):
        execute(scope, evidence, check, perform, verify_native=native_allowed)
    check.assert_not_called()
    perform.assert_not_called()


@pytest.mark.parametrize("run", [None, "run-1"])
def test_authorized_scope_checked_before_action(request_scope, run):
    scope = replace(request_scope, run=run)
    events = []

    def check():
        events.append("checked")
        return True

    def perform(bound):
        events.append(bound)
        return "done"

    assert execute(scope, verified(replace(scope)), check, perform, verify_native=native_allowed) == "done"
    assert events == ["checked", scope]


@pytest.mark.parametrize("change", [
    {"client": "other"}, {"action": "publish"}, {"host": "github.example"},
    {"repo_id": 102}, {"run": "run-2"}, {"run": None},
])
def test_valid_client_cannot_reuse_grant_outside_scope(request_scope, change):
    evidence = verified(request_scope)
    perform = Mock()
    execute(request_scope, evidence, lambda: True, perform, verify_native=native_allowed)
    perform.assert_called_once_with(request_scope)
    assert_denied(replace(request_scope, **change), evidence)


def test_project_grant_does_not_cover_arbitrary_runs(request_scope):
    assert_denied(request_scope, verified(replace(request_scope, run=None)))


def test_distinct_valid_clients_cannot_share_identity_or_grant(request_scope):
    evidence = verified(request_scope)
    for other in {"cli", "core", "service"} - {request_scope.client}:
        foreign = replace(request_scope, client=other)
        assert_denied(request_scope, replace(evidence, client=other))
        assert_denied(request_scope, replace(evidence, grant=foreign))
        assert_denied(foreign, evidence)


@pytest.mark.parametrize("change", [
    {"client": None}, {"client": "other"}, {"grant": None},
    {"broker_verified": False}, {"isolated": False}, {"lock_held": False},
    {"broker_verified": 1}, {"isolated": "true"}, {"lock_held": 1},
])
def test_missing_or_unverified_context_blocks_all_access(request_scope, change):
    assert_denied(request_scope, replace(verified(request_scope), **change))


def test_boolean_is_not_a_repository_id(request_scope):
    scope = replace(request_scope, repo_id=1)
    malformed = replace(scope, repo_id=True)
    assert_denied(scope, verified(malformed))
    assert_denied(malformed, verified(scope))


def test_matching_claims_do_not_prove_identity_or_grant(request_scope):
    assert_denied(request_scope, None)
    wrong_grant = replace(request_scope, client="other")
    assert_denied(request_scope, replace(verified(request_scope), grant=wrong_grant))


@pytest.mark.parametrize("result", [False, None, 1, "true"])
def test_restart_requires_new_positive_journal_check(request_scope, result):
    evidence = verified(request_scope)
    perform = Mock()
    execute(request_scope, evidence, lambda: True, perform, verify_native=native_allowed)
    check = Mock(return_value=result)
    with pytest.raises(PermissionError):
        execute(request_scope, evidence, check, perform, verify_native=native_allowed)
    check.assert_called_once_with()
    perform.assert_called_once_with(request_scope)


def test_journal_failure_never_performs_action(request_scope):
    perform = Mock()
    check = Mock(side_effect=OSError())
    with pytest.raises(OSError):
        execute(request_scope, verified(request_scope), check, perform, verify_native=native_allowed)
    check.assert_called_once_with()
    perform.assert_not_called()


def test_native_rights_revoked_during_journal_check_block_action(request_scope):
    evidence = verified(request_scope)
    native = Mock(return_value=True)
    perform = Mock()

    def revoke():
        native.return_value = False
        return True

    with pytest.raises(PermissionError):
        execute(request_scope, evidence, revoke, perform, verify_native=native)
    assert native.call_count == 2
    perform.assert_not_called()
