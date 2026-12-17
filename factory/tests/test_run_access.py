"""T-01/T-09: trusted local controller with synthetic native evidence."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Barrier, Event
from unittest.mock import Mock

import pytest

from broker_access import Evidence, Scope
from broker_journal import Journal, JournalError
from broker_lifecycle import BrokerLifecycle
from profile_layout import ProfileLayout
from run_access import RunAccess


SCOPE = Scope("cli", "update", "github.com", 101, "ab" * 16, profile="itdesign")
PROOF = Evidence("cli", broker_verified=True, isolated=True, lock_held=True,
                 grant=SCOPE, recipient="codex", session="session-1")
EVENT = dict(run_ref=SCOPE.run, type="allocation", result="success", reason="ok",
             timestamp="2026-12-17T14:00:00Z")


def write(scope, records, journal):
    records.put(scope, 1, "plan", scope.profile)
    journal.append(EVENT)
    return "stored"


def test_reverify_after_journal_before_trusted_work(tmp_path, monkeypatch):
    steps = []
    original_open, original_check = os.open, Journal.check

    def observe_open(*args, **kwargs):
        steps.append("open")
        return original_open(*args, **kwargs)

    def observe_check(*args, **kwargs):
        result = original_check(*args, **kwargs)
        steps.append("checked")
        return result

    def verify(evidence, scope):
        assert (evidence, scope) == (PROOF, SCOPE)
        steps.append("verified")
        return True

    def perform(*args):
        assert steps[0] == "verified" and "open" in steps
        assert steps.index("open") < steps.index("checked")
        assert "verified" in steps[steps.index("checked") + 1:]
        return write(*args)

    monkeypatch.setattr(os, "open", observe_open)
    monkeypatch.setattr(Journal, "check", observe_check)
    access = RunAccess(tmp_path, verify)
    assert access.execute(SCOPE, PROOF, expected_count=0, perform=perform) == "stored"


def test_identical_run_and_project_are_independent_across_profiles(tmp_path):
    files = set()
    for profile, recipient in (("itdesign", "codex"), ("themattcode", "claude")):
        scope = replace(SCOPE, profile=profile)
        evidence = replace(PROOF, recipient=recipient, grant=scope)
        RunAccess(tmp_path, lambda *_: True).execute(scope, evidence, expected_count=0, perform=write)
        paths = ProfileLayout(tmp_path).for_run(scope)
        record, = (p for p in paths.records.rglob("*") if p.is_file())
        event, = paths.journal.iterdir()
        for path in (record, event):
            assert path.stat().st_ino not in files
            files.add(path.stat().st_ino)
            assert json.loads(path.read_bytes())["profile"] == profile


@pytest.mark.parametrize("evidence", [
    None, replace(PROOF, recipient="claude"), replace(PROOF, session=""),
    replace(PROOF, grant=replace(SCOPE, profile="themattcode")),
])
def test_unbound_access_never_opens_storage(tmp_path, evidence, monkeypatch):
    perform = Mock()
    with monkeypatch.context() as patch:
        opened = Mock(side_effect=AssertionError("premature storage access"))
        patch.setattr(os, "open", opened)
        with pytest.raises(PermissionError):
            RunAccess(tmp_path, lambda *_: True).execute(SCOPE, evidence, expected_count=0, perform=perform)
        opened.assert_not_called()
    perform.assert_not_called()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("checks", [[False], [True, False]])
def test_stale_native_verification_blocks_work(tmp_path, checks):
    perform = Mock()
    verify = Mock(side_effect=checks)
    with pytest.raises(PermissionError):
        RunAccess(tmp_path, verify).execute(SCOPE, PROOF, expected_count=0, perform=perform)
    assert verify.call_count == len(checks)
    perform.assert_not_called()


@pytest.mark.parametrize("count", [None, False, -1, 0.0, 1])
def test_no_work_without_matching_checkpoint(tmp_path, count):
    perform = Mock()
    with pytest.raises((PermissionError, ValueError)):
        RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=count, perform=perform)
    perform.assert_not_called()


def test_missing_checkpoint_cannot_default_to_empty(tmp_path):
    perform = Mock()
    with pytest.raises(TypeError):
        RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, perform=perform)
    perform.assert_not_called()


@pytest.mark.parametrize("corrupt", [True, False])
def test_wrong_run_or_corrupt_journal_stops_restart(tmp_path, corrupt):
    RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=0, perform=write)
    path, = ProfileLayout(tmp_path).for_run(SCOPE).journal.iterdir()
    envelope = json.loads(path.read_bytes())
    envelope["data"]["run_ref"] = "cd" * 16
    bad = b'{"version":' if corrupt else json.dumps(envelope).encode()
    path.unlink()
    path.write_bytes(bad)
    path.chmod(0o600)
    perform = Mock()
    with pytest.raises(PermissionError):
        RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=1, perform=perform)
    perform.assert_not_called()
    assert path.read_bytes() == bad


def test_second_process_is_excluded_only_while_active(tmp_path):
    child = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from broker_access import Evidence, Scope
from run_access import RunAccess
scope = Scope("cli", "update", "github.com", 101, "ab" * 16, profile="itdesign")
proof = Evidence("cli", broker_verified=True, isolated=True, lock_held=True,
                 grant=scope, recipient="codex", session="session-2")
try:
    RunAccess(Path(sys.argv[2]), lambda *_: True).execute(
        scope, proof, expected_count=0, perform=lambda *_: print("active"))
except (PermissionError, BlockingIOError):
    print("blocked")
"""
    scripts = Path(__file__).resolve().parents[1] / "scripts"

    def compete(*_):
        result = subprocess.run([sys.executable, "-I", "-c", child, scripts, tmp_path],
                                capture_output=True, timeout=5, check=True, text=True)
        return result.stdout.strip()

    access = RunAccess(tmp_path, lambda *_: True)
    assert access.execute(SCOPE, PROOF, expected_count=0, perform=compete) == "blocked"
    assert compete() == "active"


@pytest.mark.parametrize("second_count", [0, 1], ids=["stale", "current"])
def test_overlapping_clients_share_run_and_recheck_after_write(tmp_path, monkeypatch, second_count):
    access = RunAccess(tmp_path, lambda *_: True)
    writing, joined, committed = Event(), Event(), Event()
    client, check = BrokerLifecycle.client, Journal.check
    owners, readers = [], []

    @contextmanager
    def observe_client(owner):
        with client(owner) as value:
            owners.append(owner)
            if writing.is_set():
                joined.set()
            yield value

    def observe_check(journal, *args, **kwargs):
        readers.append((journal, committed.is_set()))
        return check(journal, *args, **kwargs)

    def first(scope, records, journal):
        writing.set()
        assert joined.wait(5), "second client did not share the active run"
        journal.append(EVENT)
        committed.set()
        return journal

    monkeypatch.setattr(BrokerLifecycle, "client", observe_client)
    monkeypatch.setattr(Journal, "check", observe_check)
    second = Mock()
    with ThreadPoolExecutor(max_workers=2) as pool:
        writer = pool.submit(access.execute, SCOPE, PROOF, expected_count=0, perform=first)
        assert writing.wait(5)
        reader = pool.submit(access.execute, SCOPE, PROOF, expected_count=second_count, perform=second)
        journal = writer.result(timeout=5)
        if second_count == 0:
            with pytest.raises(PermissionError):
                reader.result(timeout=5)
            second.assert_not_called()
        else:
            reader.result(timeout=5)
            second.assert_called_once()
            assert second.call_args.args[2] is journal
    assert len(owners) == 2 and owners[0] is owners[1]
    assert readers == [(journal, False), (journal, True)]


def test_independent_runs_execute_simultaneously_on_same_controller(tmp_path):
    access = RunAccess(tmp_path, lambda *_: True)
    both_active = Barrier(2, timeout=5)

    def perform(scope, records, journal):
        both_active.wait()
        journal.append(dict(EVENT, run_ref=scope.run))
        return journal

    def start(scope):
        return access.execute(scope, replace(PROOF, grant=scope), expected_count=0, perform=perform)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.map(start, [SCOPE, replace(SCOPE, run="cd" * 16)])
    assert first is not second


def test_action_exception_releases_run_and_preserves_checkpoint(tmp_path):
    access = RunAccess(tmp_path, lambda *_: True)
    opened = []

    def interrupt(scope, records, journal):
        opened.append(journal)
        journal.append(EVENT)
        raise RuntimeError("interrupted")

    with pytest.raises(RuntimeError):
        access.execute(SCOPE, PROOF, expected_count=0, perform=interrupt)
    with pytest.raises(JournalError):
        opened[0].check()
    after = Mock()
    RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=1, perform=after)
    after.assert_called_once()
