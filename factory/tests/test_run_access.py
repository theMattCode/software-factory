"""T-01/T-09: trusted local controller with synthetic native evidence."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
import fcntl
import json
import os
from pathlib import Path
import select
import stat
import subprocess
import sys
from threading import Barrier, Event
from unittest.mock import Mock

import pytest

import broker_records
from broker_access import Evidence, Scope
from broker_journal import Journal, JournalError
from broker_lifecycle import BrokerLifecycle
from broker_records import RecordError
from profile_layout import LayoutError, ProfileLayout
from run_access import RunAccess


SCOPE = Scope("cli", "update", "github.com", 101, "ab" * 16, profile="itdesign")
PROOF = Evidence("cli", broker_verified=True, isolated=True, lock_held=True,
                 grant=SCOPE, recipient="codex", session="session-1")
EVENT = dict(run_ref=SCOPE.run, type="allocation", result="success", reason="ok",
             timestamp="2026-12-17T14:00:00Z")


def initialize(root, scope=SCOPE, evidence=PROOF):
    access = RunAccess(root, lambda *_: True)
    creation = replace(scope, action="initialize")
    access.initialize(creation, replace(evidence, grant=creation))
    return access


def event_file(directory):
    path, = directory.rglob("*.json")
    return path


def write(scope, records, journal):
    records.put(scope, 1, "plan", scope.profile)
    journal.append(EVENT)
    return "stored"


def test_reverify_after_journal_before_trusted_work(tmp_path, monkeypatch):
    initialize(tmp_path)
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
        initialize(tmp_path, scope, evidence).execute(scope, evidence, expected_count=0, perform=write)
        paths = ProfileLayout(tmp_path).for_run(scope)
        record, = (p for p in paths.records.rglob("*") if p.is_file())
        event = event_file(paths.journal)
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
    initialize(tmp_path)
    perform = Mock()
    verify = Mock(side_effect=checks)
    with pytest.raises(PermissionError):
        RunAccess(tmp_path, verify).execute(SCOPE, PROOF, expected_count=0, perform=perform)
    assert verify.call_count == len(checks)
    perform.assert_not_called()


@pytest.mark.parametrize("count", [None, False, -1, 0.0, 1])
def test_no_work_without_matching_checkpoint(tmp_path, count):
    initialize(tmp_path)
    perform = Mock()
    with pytest.raises((PermissionError, ValueError)):
        RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=count, perform=perform)
    perform.assert_not_called()


def test_missing_checkpoint_cannot_default_to_empty(tmp_path):
    initialize(tmp_path)
    perform = Mock()
    with pytest.raises(TypeError):
        RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, perform=perform)
    perform.assert_not_called()


@pytest.mark.parametrize("corrupt", [True, False])
def test_wrong_run_or_corrupt_journal_stops_restart(tmp_path, corrupt):
    initialize(tmp_path)
    RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=0, perform=write)
    path = event_file(ProfileLayout(tmp_path).for_run(SCOPE).journal)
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
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from broker_access import Evidence, Scope
from run_access import RunAccess
scope = Scope("cli", "update", "github.com", 101, "ab" * 16, profile="itdesign")
proof = Evidence("cli", broker_verified=True, isolated=True, lock_held=True,
                 grant=scope, recipient="codex", session="session-2")
attempts = []
def observe(event, args):
    if event in ("open", "os.mkdir") and isinstance(args[0], (str, bytes)):
        if set(Path(os.fsdecode(args[0])).parts).intersection(sys.argv[3:]):
            attempts.append(event)
sys.addaudithook(observe)
try:
    RunAccess(Path(sys.argv[2]), lambda *_: True).execute(
        scope, proof, expected_count=0, perform=lambda *_: print("active"))
except (PermissionError, BlockingIOError):
    assert not attempts, attempts
    print("blocked")
"""
    scripts = Path(__file__).resolve().parents[1] / "scripts"

    def compete(*_):
        names = [p.name for p in (paths.records, paths.journal, paths.cache, paths.temporary)]
        before = snapshot(tmp_path)
        result = subprocess.run([sys.executable, "-I", "-c", child, scripts, tmp_path, *names],
                                capture_output=True, timeout=5, check=True, text=True)
        assert snapshot(tmp_path) == before
        return result.stdout.strip()

    paths = ProfileLayout(tmp_path).for_run(SCOPE)
    access = RunAccess(tmp_path, lambda *_: True)
    assert access.execute(SCOPE, PROOF, expected_count=0, perform=compete) == "blocked"
    assert compete() == "active"


@pytest.mark.parametrize("second_count", [0, 1], ids=["stale", "current"])
def test_overlapping_clients_share_run_and_recheck_after_write(tmp_path, monkeypatch, second_count):
    initialize(tmp_path)
    access = RunAccess(tmp_path, lambda *_: True)
    writing, joined, committed = Event(), Event(), Event()
    client, check = BrokerLifecycle.client, Journal.check
    owners, readers, saved = [], [], []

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
        saved.append((records, journal))
        writing.set()
        assert joined.wait(5), "second client did not share the active run"
        journal.append(EVENT)
        committed.set()
        return journal

    monkeypatch.setattr(BrokerLifecycle, "client", observe_client)
    monkeypatch.setattr(Journal, "check", observe_check)
    def followup(scope, records, journal):
        assert_revoked(*saved[0])
        records.put(scope, 1, "plan", "fresh")
        journal.append(dict(EVENT, type="gate"))

    second = Mock(side_effect=followup)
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
            assert second.call_args.args[2] is not journal
            assert_revoked(*second.call_args.args[1:])
    assert len(owners) == 2 and owners[0] is owners[1]
    assert len(readers) == 2 and readers[0][0] is readers[1][0]
    assert [committed for _, committed in readers] == [False, True]
    assert_revoked(*saved[0])


def test_independent_runs_execute_simultaneously_on_same_controller(tmp_path):
    access = RunAccess(tmp_path, lambda *_: True)
    scopes = [SCOPE, replace(SCOPE, run="cd" * 16)]
    for scope in scopes:
        initialize(tmp_path, scope, replace(PROOF, grant=scope))
    both_active = Barrier(2, timeout=5)

    def perform(scope, records, journal):
        both_active.wait()
        journal.append(dict(EVENT, run_ref=scope.run))
        return journal

    def start(scope):
        return access.execute(scope, replace(PROOF, grant=scope), expected_count=0, perform=perform)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.map(start, scopes)
    assert first is not second


def test_action_exception_releases_run_and_preserves_checkpoint(tmp_path):
    initialize(tmp_path)
    access = RunAccess(tmp_path, lambda *_: True)
    opened = []

    def interrupt(scope, records, journal):
        opened.append((records, journal))
        journal.append(EVENT)
        raise RuntimeError("interrupted")

    with pytest.raises(RuntimeError):
        access.execute(SCOPE, PROOF, expected_count=0, perform=interrupt)
    assert_revoked(*opened[0])
    after = Mock()
    RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=1, perform=after)
    after.assert_called_once()


def snapshot(root):
    return {path: path.read_bytes() if path.is_file() else None for path in root.rglob("*")}


def assert_revoked(records, journal):
    with pytest.raises((RecordError, PermissionError)):
        records.get(SCOPE, 1, "plan")
    with pytest.raises((RecordError, PermissionError)):
        records.put(SCOPE, 2, "plan", "stale")
    with pytest.raises((JournalError, PermissionError)):
        journal.check()
    with pytest.raises((JournalError, PermissionError)):
        journal.append(EVENT)


@pytest.mark.parametrize("change", [
    {"client": "core"}, {"action": "read"}, {"profile": "themattcode"},
    {"host": "github.example"}, {"repo_id": 202}, {"run": "cd" * 16},
])
def test_record_views_reject_changed_scope_before_open(tmp_path, monkeypatch, change):
    initialize(tmp_path)
    foreign = replace(SCOPE, **change)

    def perform(scope, records, journal):
        records.put(scope, 1, "plan", "original")
        assert records.get(scope, 1, "plan") == "original"
        before = snapshot(tmp_path)
        with monkeypatch.context() as patch:
            opened = Mock(side_effect=AssertionError("foreign file access"))
            patch.setattr(os, "open", opened)
            with pytest.raises((RecordError, PermissionError)):
                records.get(foreign, 1, "plan")
            with pytest.raises((RecordError, PermissionError)):
                records.put(foreign, 2, "gate", "wrong")
            opened.assert_not_called()
        assert snapshot(tmp_path) == before

    RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=0, perform=perform)


@pytest.mark.parametrize("change", [{"repo_id": 202}, {"host": "github.example"}])
@pytest.mark.parametrize("swap", ["contents", "journal", "slot"])
def test_swapped_project_events_rejected_even_with_same_run_and_count(tmp_path, change, swap):
    scopes = [SCOPE, replace(SCOPE, **change)]
    paths = []
    for scope, kind in zip(scopes, ("allocation", "gate")):
        initialize(tmp_path, scope, replace(PROOF, grant=scope)).execute(
            scope, replace(PROOF, grant=scope), expected_count=0,
            perform=lambda _, records, journal: journal.append(dict(EVENT, type=kind)))
        paths.append(ProfileLayout(tmp_path).for_run(scope).journal)
    left, right = paths
    assert event_file(left).read_bytes() != event_file(right).read_bytes()
    identities = [path.stat() for path in paths]
    if swap == "slot":
        left, right = event_file(left).parent, event_file(right).parent
        assert left.name == right.name
    elif swap == "contents":
        left, right = event_file(left), event_file(right)
    temp = left.rename(tmp_path / "swap")
    right.rename(left)
    temp.rename(right)
    if swap == "slot":
        assert all(os.path.samestat(p.stat(), info) for p, info in zip(paths, identities))
    before = snapshot(tmp_path)
    for scope in scopes:
        perform = Mock()
        with pytest.raises(PermissionError):
            RunAccess(tmp_path, lambda *_: True).execute(
                scope, replace(PROOF, grant=scope), expected_count=1, perform=perform)
        perform.assert_not_called()
    assert snapshot(tmp_path) == before


def _hold_run(root, scope, count, pipe, access=None):
    """Expose deterministic checkpoints while the callback owns the run lock."""
    if access is None:
        access = RunAccess(root, lambda *_: True)

    def perform(bound, records, journal):
        pipe.send("active")
        while pipe.poll(10):
            event = pipe.recv()
            if event is None:
                return
            journal.append(event)
            pipe.send("written")
        raise TimeoutError("test controller failed to release callback")

    access.execute(scope, replace(PROOF, grant=scope), expected_count=count, perform=perform)
    pipe.send("closed")


@contextmanager
def active_run(root, scope, count=0, access=None):
    from multiprocessing import get_context
    from threading import Thread

    context = get_context("spawn")
    local, remote = context.Pipe()
    worker = context.Process if access is None else Thread
    task = worker(target=_hold_run, args=(root, scope, count, remote, access))
    task.start()

    def expect(state):
        assert local.poll(5) and local.recv() == state

    def append(event):
        local.send(event)
        expect("written")

    try:
        expect("active")
        yield append
    finally:
        local.send(None)
        task.join(5)
        if task.is_alive() and access is None:
            task.kill()
            task.join()
        assert not task.is_alive()
        expect("closed")
        local.close()
        remote.close()


@pytest.mark.parametrize("separate_process", [False, True])
@pytest.mark.parametrize("same_project", [False, True])
def test_interleaved_journals_remain_independent(tmp_path, separate_process, same_project):
    other = replace(SCOPE, repo_id=101 if same_project else 202, run="cd" * 16)
    access = RunAccess(tmp_path, lambda *_: True)
    events = [dict(EVENT, type=kind) for kind in ("allocation", "gate")]
    others = [dict(EVENT, run_ref=other.run, type=kind)
              for kind in ("allocation", "network_decision", "gate")]
    layout = ProfileLayout(tmp_path)
    first, second = layout.for_run(SCOPE), layout.for_run(other)
    with active_run(tmp_path, other, access=None if separate_process else access) as append_b:
        with active_run(tmp_path, SCOPE, access=access) as append_a:
            append_a(events[0])
            append_b(others[0])
            append_a(events[1])
            append_b(others[1])
        with first.lock.open("rb+") as released, second.lock.open("rb+") as held:
            fcntl.flock(released, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with pytest.raises(BlockingIOError):
                fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        append_b(others[2])
    for scope, expected in ((SCOPE, events), (other, others)):
        result = RunAccess(tmp_path, lambda *_: True).execute(
            scope, replace(PROOF, grant=scope), expected_count=len(expected),
            perform=lambda _, records, journal: journal.check())
        assert result == expected


def test_returned_views_stay_revoked_during_subsequent_process_access(tmp_path):
    initialize(tmp_path)
    def save(scope, records, journal):
        write(scope, records, journal)
        return records, journal

    views = RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=0, perform=save)
    before = snapshot(tmp_path)
    assert_revoked(*views)
    with active_run(tmp_path, SCOPE, count=1):
        assert_revoked(*views)
    assert snapshot(tmp_path) == before


def test_run_directories_created_and_opened_under_exclusive_lock(tmp_path, monkeypatch):
    template = tmp_path / "template"
    template.mkdir(mode=0o700)
    paths = ProfileLayout(template).for_run(SCOPE)
    root = tmp_path / "fresh"
    root.mkdir(mode=0o700)
    lock = root / paths.lock.relative_to(template)
    directories = (paths.records, paths.journal, paths.cache, paths.temporary)
    names = {path.name for path in directories}
    attempts = set()

    def guard(operation):
        def observe(path, *args, **kwargs):
            if Path(os.fsdecode(path)).name in names:
                with lock.open("rb+") as competing:
                    with pytest.raises(BlockingIOError):
                        fcntl.flock(competing, fcntl.LOCK_EX | fcntl.LOCK_NB)
                attempts.add(Path(os.fsdecode(path)).name)
            return operation(path, *args, **kwargs)
        return observe

    monkeypatch.setattr(os, "open", guard(os.open))
    monkeypatch.setattr(os, "mkdir", guard(os.mkdir))
    initialize(root).execute(SCOPE, PROOF, expected_count=0, perform=write)
    assert attempts == names


def assert_damaged_run_blocked(root, count):
    before = snapshot(root)
    perform = Mock()
    with pytest.raises((PermissionError, LayoutError, BlockingIOError)):
        RunAccess(root, lambda *_: True).execute(SCOPE, PROOF, expected_count=count, perform=perform)
    perform.assert_not_called()
    assert snapshot(root) == before


@pytest.mark.parametrize("replace_lock", [False, True])
def test_lost_lock_with_live_descriptor_is_never_recreated_or_adopted(tmp_path, replace_lock):
    paths = ProfileLayout(tmp_path).for_run(SCOPE)
    with paths.lock.open("rb+") as original, active_run(tmp_path, SCOPE):
        with pytest.raises(BlockingIOError):
            fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
        paths.lock.unlink()
        if replace_lock:
            paths.lock.touch(mode=0o600)
            assert not os.path.samestat(os.fstat(original.fileno()), paths.lock.stat())
        assert_damaged_run_blocked(tmp_path, 0)
        with pytest.raises(BlockingIOError):
            fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert_damaged_run_blocked(tmp_path, 0)


@pytest.mark.parametrize("field", ["records", "journal", "cache", "temporary"])
def test_missing_directory_never_repaired_on_restart(tmp_path, field):
    initialize(tmp_path)
    RunAccess(tmp_path, lambda *_: True).execute(SCOPE, PROOF, expected_count=0, perform=write)
    paths = ProfileLayout(tmp_path).for_run(SCOPE)
    getattr(paths, field).rename(tmp_path / "removed")
    assert_damaged_run_blocked(tmp_path, 1)


@pytest.mark.parametrize("method", ["get", "put", "check", "append"])
def test_revocation_during_action_permanently_invalidates_view(tmp_path, monkeypatch, method):
    initialize(tmp_path)
    verify = Mock(return_value=True)
    completed = Mock()

    def perform(scope, records, journal):
        write(scope, records, journal)
        actions = {
            "get": lambda: records.get(scope, 1, "plan"),
            "put": lambda: records.put(scope, 2, "plan", "unauthorized"),
            "check": journal.check,
            "append": lambda: journal.append(dict(EVENT, type="gate")),
        }
        before = snapshot(tmp_path)
        verify.reset_mock()
        with monkeypatch.context() as patch:
            opened = Mock(side_effect=AssertionError("access after revocation"))
            patch.setattr(os, "open", opened)
            verify.return_value = False
            with pytest.raises((PermissionError, RecordError, JournalError)):
                actions[method]()
            verify.assert_called_with(PROOF, SCOPE)
            verify.return_value = True
            assert_revoked(records, journal)
            opened.assert_not_called()
        assert snapshot(tmp_path) == before
        completed()

    with pytest.raises(PermissionError):
        RunAccess(tmp_path, verify).execute(SCOPE, PROOF, expected_count=0, perform=perform)
    completed.assert_called_once_with()


def test_bound_journal_collision_preserves_first_published_event(tmp_path, monkeypatch):
    winner_root, root = tmp_path / "winner", tmp_path / "runner"
    for directory in (winner_root, root):
        directory.mkdir(mode=0o700)
    winner = dict(EVENT, type="gate")
    initialize(winner_root).execute(
        SCOPE, PROOF, expected_count=0,
        perform=lambda _, records, journal: journal.append(winner))
    source = ProfileLayout(winner_root).for_run(SCOPE).journal
    slot, = source.iterdir()
    assert slot.is_dir()
    original = event_file(slot)
    payload = original.read_bytes()
    target = ProfileLayout(root).for_run(SCOPE).journal
    mkdir = os.mkdir
    collisions = []
    completed = Mock()

    def collide(path, *args, **kwargs):
        if Path(os.fsdecode(path)).name == slot.name:
            collisions.append(slot.name)
            slot.rename(target / slot.name)
        return mkdir(path, *args, **kwargs)

    def publish(_, records, journal):
        with monkeypatch.context() as patch:
            patch.setattr(os, "mkdir", collide)
            with pytest.raises((JournalError, OSError)):
                journal.append(EVENT)
        assert collisions == [slot.name]
        with pytest.raises((JournalError, PermissionError)):
            journal.append(EVENT)
        completed()

    access = RunAccess(root, lambda *_: True)
    with pytest.raises(PermissionError):
        access.execute(SCOPE, PROOF, expected_count=0, perform=publish)
    completed.assert_called_once_with()
    winning_path = target / slot.name / original.name
    assert snapshot(target) == {winning_path.parent: None, winning_path: payload}
    stale = Mock()
    with pytest.raises(PermissionError):
        access.execute(SCOPE, PROOF, expected_count=0, perform=stale)
    stale.assert_not_called()
    access.execute(SCOPE, PROOF, expected_count=1,
                   perform=lambda _, records, journal: journal.append(EVENT))
    assert winning_path.read_bytes() == payload
    assert access.execute(SCOPE, PROOF, expected_count=2,
                          perform=lambda _, records, journal: journal.check()) == [winner, EVENT]


def test_creation_and_update_authorizations_are_not_interchangeable(tmp_path):
    creation = replace(SCOPE, action="initialize")
    proof = replace(PROOF, grant=creation)
    access = RunAccess(tmp_path, lambda *_: True)
    for scope, evidence in ((SCOPE, PROOF), (creation, PROOF), (SCOPE, proof)):
        with pytest.raises(PermissionError):
            access.initialize(scope, evidence)
    assert_damaged_run_blocked(tmp_path, 0)
    assert not list(tmp_path.iterdir())
    access.initialize(creation, proof)
    before = snapshot(tmp_path)
    for scope, evidence in ((creation, proof), (creation, PROOF), (SCOPE, proof)):
        perform = Mock()
        with pytest.raises(PermissionError):
            access.execute(scope, evidence, expected_count=0, perform=perform)
        perform.assert_not_called()
    with pytest.raises(PermissionError):
        access.initialize(creation, proof)
    assert snapshot(tmp_path) == before


def test_lost_profile_never_allows_second_creation_with_empty_journal(tmp_path):
    root = tmp_path / "store"
    root.mkdir(mode=0o700)
    initialize(root).execute(SCOPE, PROOF, expected_count=0,
                             perform=lambda s, r, j: r.put(s, 1, "plan", "original"))
    paths = ProfileLayout(root).for_run(SCOPE)
    assert not list(paths.journal.iterdir())
    assert any(p.is_file() for p in paths.records.rglob("*"))
    profile = root / paths.lock.relative_to(root).parts[0]

    def assert_lost():
        before = snapshot(tmp_path)
        assert_damaged_run_blocked(root, 0)
        with pytest.raises(PermissionError):
            initialize(root)
        assert snapshot(tmp_path) == before

    with paths.lock.open("rb+") as old, active_run(root, SCOPE):
        profile.rename(tmp_path / "removed")
        assert_lost()
        with pytest.raises(BlockingIOError):
            fcntl.flock(old, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert_lost()


@pytest.mark.parametrize("method", ["get", "put"])
def test_records_directory_replaced_at_open_denies_actual_file_access(tmp_path, monkeypatch, method):
    access = initialize(tmp_path)
    access.execute(SCOPE, PROOF, expected_count=0, perform=write)
    records = ProfileLayout(tmp_path).for_run(SCOPE).records
    original = tmp_path / "original"
    substitute = tmp_path / "substitute"
    substitute.mkdir(mode=0o700)
    # A get must fail on identity, not merely because the replacement is empty.
    for path in records.rglob("*"):
        copy = substitute / path.relative_to(records)
        if path.is_dir():
            copy.mkdir(mode=0o700)
        else:
            copy.write_bytes(path.read_bytes())
            copy.chmod(0o600)
    open_directory = broker_records.open_directory
    original_open = os.open
    observed = []

    def swap(path):
        # Target Records._open only, after the separate layout validation.
        assert path == records
        records.rename(original)
        substitute.rename(records)
        observed.append("swapped")
        return open_directory(path)

    def observe_file(path, *args, **kwargs):
        fd = kwargs.get("dir_fd")
        if observed and fd is not None and os.path.samestat(os.fstat(fd), records.stat()):
            observed.append("file access")
        return original_open(path, *args, **kwargs)

    def perform(scope, view, journal):
        with monkeypatch.context() as patch:
            patch.setattr(broker_records, "open_directory", swap)
            patch.setattr(os, "open", observe_file)
            if method == "get":
                view.get(scope, 1, "plan")
            else:
                view.put(scope, 2, "plan", "forbidden")
            observed.append("used")

    prior = {p.relative_to(records): value for p, value in snapshot(records).items()}
    with pytest.raises((PermissionError, RecordError)):
        access.execute(SCOPE, PROOF, expected_count=1, perform=perform)
    assert observed == ["swapped"]
    for directory in (records, original):
        assert {p.relative_to(directory): value for p, value in snapshot(directory).items()} == prior


@pytest.mark.parametrize("failure", ["file", "reserved", "linked", "slot", "parent"])
def test_project_journal_failure_requires_independent_checkpoint(tmp_path, monkeypatch, failure):
    def open_journal():
        return Journal(tmp_path, profile=SCOPE.profile, project=(SCOPE.host, SCOPE.repo_id))

    journal = open_journal()
    assert journal.check(expected_count=0, expected_run_ref=SCOPE.run) == []
    journal.append(EVENT)
    before = snapshot(tmp_path)
    next_event = dict(EVENT, type="gate")
    fsync, mkdir, link = os.fsync, os.mkdir, os.link
    steps = []

    def step(name):
        steps.append(name)
        if name == failure:
            raise OSError("injected failure")

    def sync(fd):
        info = os.fstat(fd)
        if stat.S_ISDIR(info.st_mode):
            step("parent" if os.path.samestat(info, tmp_path.stat()) else "slot")
        else:
            path, = (p for p in tmp_path.iterdir() if os.path.samestat(info, p.stat()))
            assert json.loads(path.read_bytes()) == {
                "version": 1, "profile": SCOPE.profile, "data": next_event}
            step("file")
        fsync(fd)

    def reserve(*args, **kwargs):
        mkdir(*args, **kwargs)
        step("reserved")

    def publish(*args, **kwargs):
        link(*args, **kwargs)
        step("linked")

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", sync)
        patch.setattr(os, "mkdir", reserve)
        patch.setattr(os, "link", publish)
        with pytest.raises((JournalError, OSError)):
            journal.append(next_event)
    order = ["file", "reserved", "linked", "slot", "parent"]
    prefix = order[:order.index(failure) + 1]
    assert steps[:len(prefix)] == prefix
    after = snapshot(tmp_path)
    assert before.items() <= after.items()
    added = after.keys() - before.keys()
    if failure == "file":
        assert not added
    elif failure == "reserved":
        slot, = added
        assert slot.is_dir() and not list(slot.iterdir())
    else:
        assert len(added) == 2
        event, = (p for p in added if p.is_file())
        assert event.parent in added and json.loads(event.read_bytes())["data"] == next_event
    with pytest.raises(JournalError):
        journal.append(next_event)
    journal.close()
    expected = [EVENT] if failure == "file" else [EVENT, next_event]
    for count in (1, 2):
        reopened = open_journal()
        with pytest.raises(JournalError):
            reopened.append(next_event)
        if failure == "reserved" or count != len(expected):
            with pytest.raises(JournalError):
                reopened.check(expected_count=count, expected_run_ref=SCOPE.run)
            with pytest.raises(JournalError):
                reopened.append(next_event)
        else:
            assert reopened.check(expected_count=count, expected_run_ref=SCOPE.run) == expected
        reopened.close()
        assert snapshot(tmp_path) == after


def swap_directories(left, right, staging):
    left.rename(staging)
    right.rename(left)
    staging.rename(right)


def assert_both_refused(root, scopes, count):
    before = snapshot(root)
    for scope in scopes:
        perform = Mock()
        with pytest.raises((PermissionError, LayoutError, BlockingIOError)):
            RunAccess(root, lambda *_: True).execute(
                scope, replace(PROOF, grant=scope), expected_count=count, perform=perform)
        perform.assert_not_called()
        assert snapshot(root) == before


@pytest.mark.parametrize("change", [{"run": "cd" * 16}, {"repo_id": 202}, {"host": "github.example"}])
def test_swapped_runs_and_proofs_cannot_rebind_live_or_released_lock(tmp_path, change):
    scopes = [SCOPE, replace(SCOPE, **change)]
    runs, proofs = [], []
    for scope in scopes:
        existing = set(tmp_path.glob(".layout-*"))
        initialize(tmp_path, scope, replace(PROOF, grant=scope))
        proof, = set(tmp_path.glob(".layout-*")) - existing
        proofs.append(proof)
        paths = ProfileLayout(tmp_path).for_run(scope)
        assert not list(paths.journal.iterdir())
        runs.append(paths.lock.parent)

    with active_run(tmp_path, SCOPE):
        swap_directories(*runs, tmp_path / "run-swap")
        swap_directories(*proofs, tmp_path / "proof-swap")
        assert_both_refused(tmp_path, scopes, 0)
    assert_both_refused(tmp_path, scopes, 0)


@pytest.mark.parametrize("damage", ["missing", "wrong"])
def test_layout_requires_its_own_binding(tmp_path, damage):
    initialize(tmp_path)
    path, = tmp_path.glob(".layout-*/identity.json")
    key = path.parent.name.removeprefix(".layout-")
    envelope = json.loads(path.read_bytes())
    assert envelope["data"]["binding"] == key
    if damage == "missing":
        del envelope["data"]["binding"]
    else:
        envelope["data"]["binding"] = ("1" if key[0] == "0" else "0") + key[1:]
    mode = stat.S_IMODE(path.stat().st_mode)
    path.chmod(mode | stat.S_IWUSR)
    try:
        path.write_text(json.dumps(envelope), encoding="utf-8")
    finally:
        path.chmod(mode)
    assert_damaged_run_blocked(tmp_path, 0)


def test_swapped_intact_slots_require_expected_run_reference(tmp_path):
    scopes = [SCOPE, replace(SCOPE, run="cd" * 16)]
    journals = []
    for scope in scopes:
        proof = replace(PROOF, grant=scope)
        event = dict(EVENT, run_ref=scope.run)
        access = initialize(tmp_path, scope, proof)
        access.execute(scope, proof, expected_count=0, perform=lambda s, r, j: j.append(event))
        assert access.execute(scope, proof, expected_count=1,
                              perform=lambda s, r, j: j.check()) == [event]
        journals.append(ProfileLayout(tmp_path).for_run(scope).journal)
    identities = [path.stat() for path in journals]
    left, right = [event_file(path) for path in journals]
    assert left.parent.name == right.parent.name
    originals = [left.read_bytes(), right.read_bytes()]
    swap_directories(left.parent, right.parent, tmp_path / "slot-swap")
    for path, info in zip(journals, identities):
        assert os.path.samestat(path.stat(), info)
    assert (left.parent / right.name).read_bytes() == originals[1]
    assert (right.parent / left.name).read_bytes() == originals[0]
    assert_both_refused(tmp_path, scopes, 1)
