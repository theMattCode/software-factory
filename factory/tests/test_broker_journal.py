"""T-09 / ADR-0020: per-run journal inside a locked, isolated test directory."""
import json
import os
import stat
from unittest.mock import Mock

import pytest

from broker_access import Evidence, Scope, execute
from broker_journal import Journal, JournalError
from broker_lifecycle import BrokerLifecycle


EVENT = dict(run_ref="ab" * 16, type="allocation", timestamp="2026-12-17T14:00:00Z",
             result="success", reason="ok")
PENDING = dict(EVENT, result="pending", reason="started")


def checked(directory):
    journal = Journal(directory, profile="itdesign")
    assert journal.check() == []
    return journal


def snapshot(directory):
    return {path: path.read_bytes() for path in directory.iterdir()}


def test_one_complete_file_per_event_in_order_and_restart_requires_check(tmp_path):
    events = [
        PENDING, EVENT, dict(EVENT, type="boundary", result="denied", reason="policy"),
        dict(EVENT, type="gate", result="failure", reason="io"),
        dict(EVENT, type="network_decision"),
        dict(EVENT, type="publication_decision", result="denied", reason="policy"),
        dict(EVENT, type="publication", result="failure", reason="io"),
    ]
    journal = checked(tmp_path)
    before = {}
    for event in events:
        journal.append(event)
        after = snapshot(tmp_path)
        assert before.items() <= after.items()
        path, = after.keys() - before.keys()
        assert path.is_file() and not path.is_symlink()
        assert json.loads(after[path].decode("utf-8")) == {"version": 1, "profile": "itdesign", "data": event}
        before = after
    journal.close()
    with pytest.raises(JournalError):
        journal.append(EVENT)
    reopened = Journal(tmp_path, profile="itdesign")
    with pytest.raises(JournalError):
        reopened.append(EVENT)
    assert reopened.check() == events
    assert snapshot(tmp_path) == before
    reopened.close()


@pytest.mark.parametrize("change", [
    {"person": "secret"}, {"run_ref": "person@example.com"}, {"run_ref": 123},
    {"timestamp": "2026-02-30T00:00:00Z"}, {"timestamp": None},
    {"type": "free text"}, {"type": ["gate"]}, {"result": True},
    {"result": "unknown"}, {"reason": "token=secret"}, {"reason": "policy"},
])
def test_rejects_malformed_event_on_write_and_read(tmp_path, change):
    malformed = dict(EVENT, **change)
    journal = checked(tmp_path)
    with pytest.raises(JournalError):
        journal.append(malformed)
    assert not list(tmp_path.iterdir())
    journal.close()
    journal = checked(tmp_path)
    journal.append(EVENT)
    journal.close()
    path, = tmp_path.iterdir()
    path.unlink()
    path.write_text(json.dumps({"version": 1, "profile": "itdesign", "data": malformed}), encoding="utf-8")
    assert_blocked(tmp_path)


def assert_blocked(directory):
    journal = Journal(directory, profile="itdesign")
    with pytest.raises((JournalError, OSError)):
        journal.check()
    with pytest.raises(JournalError):
        journal.append(EVENT)
    journal.close()


DATA = json.dumps(EVENT).encode()


@pytest.mark.parametrize("raw", [
    b"\xff", b'{"version":1', b"[]", b'{"version":1,"profile":"itdesign","data":{}}',
    b'{"version":true,"profile":"itdesign","data":' + DATA + b'}',
    b'{"version":1.0,"profile":"itdesign","data":' + DATA + b'}',
    b'{"version":2,"profile":"itdesign","data":' + DATA + b'}',
    b'{"version":1,"version":1,"profile":"itdesign","data":' + DATA + b'}',
    b'{"version":1,"extra":null,"profile":"itdesign","data":' + DATA + b'}',
    b'{"version":1,"profile":"itdesign","data":{"reason":"ok",' + DATA[1:] + b'}',
])
def test_corrupt_envelope_blocks_recovery_without_repair(tmp_path, raw):
    assert_corrupt_event_blocked(tmp_path, raw)


def test_stored_event_rejects_t01_json_errors(tmp_path, corrupt_envelope):
    assert_corrupt_event_blocked(tmp_path, corrupt_envelope(EVENT))


def assert_corrupt_event_blocked(tmp_path, raw):
    journal = checked(tmp_path)
    journal.append(EVENT)
    journal.close()
    path, = tmp_path.iterdir()
    path.unlink()
    path.write_bytes(raw)
    assert_blocked(tmp_path)
    assert snapshot(tmp_path) == {path: raw}


def test_one_run_only_even_after_restart(tmp_path):
    other = dict(EVENT, run_ref="cd" * 16)
    journal = checked(tmp_path)
    journal.append(PENDING)
    with pytest.raises(JournalError):
        journal.append(other)
    journal.close()
    reopened = Journal(tmp_path, profile="itdesign")
    assert reopened.check() == [PENDING]
    first, = tmp_path.iterdir()
    reopened.append(EVENT)
    reopened.close()
    second, = set(tmp_path.iterdir()) - {first}
    second.unlink()
    second.write_text(json.dumps({"version": 1, "profile": "itdesign", "data": other}), encoding="utf-8")
    assert_blocked(tmp_path)


def test_gap_is_never_filled_automatically(tmp_path):
    journal = checked(tmp_path)
    journal.append(PENDING)
    first, = tmp_path.iterdir()
    journal.append(EVENT)
    journal.close()
    first.unlink()
    before = snapshot(tmp_path)
    assert_blocked(tmp_path)
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("expected", [
    {"expected_count": 2}, {"expected_count": 0}, {"expected_count": True},
    {"expected_count": 1.0}, {"expected_run_ref": "cd" * 16}, {"expected_run_ref": 1},
])
def test_external_checkpoint_mismatch_revokes_write_access(tmp_path, expected):
    journal = checked(tmp_path)
    journal.append(PENDING)
    first, = tmp_path.iterdir()
    journal.append(EVENT)
    journal.close()
    last, = set(tmp_path.iterdir()) - {first}
    last.unlink()
    before = snapshot(tmp_path)
    reopened = Journal(tmp_path, profile="itdesign")
    assert reopened.check(expected_count=1, expected_run_ref=EVENT["run_ref"]) == [PENDING]
    with pytest.raises(JournalError):
        reopened.check(**expected)
    with pytest.raises(JournalError):
        reopened.append(EVENT)
    reopened.close()
    assert snapshot(tmp_path) == before


def test_empty_journal_is_bound_to_expected_run(tmp_path):
    journal = Journal(tmp_path, profile="itdesign")
    assert journal.check(expected_count=0, expected_run_ref=EVENT["run_ref"]) == []
    with pytest.raises(JournalError):
        journal.append(dict(EVENT, run_ref="cd" * 16))
    journal.close()
    assert not list(tmp_path.iterdir())


def test_authorized_operation_requires_intact_journal_after_reconnect(tmp_path):
    lock = tmp_path / "broker.lock"
    lock.touch()
    directory = tmp_path / "events"
    directory.mkdir()
    scope = Scope("cli", "update", "github.com", 101, EVENT["run_ref"], profile="itdesign")
    evidence = Evidence("cli", broker_verified=True, isolated=True, lock_held=True, grant=scope,
                        recipient="local", session="session-1")
    journals = []

    def open_journal():
        journals.append(Journal(directory, profile="itdesign"))
        return journals[-1]

    broker = BrokerLifecycle(lock, open_journal)
    perform = Mock(side_effect=lambda bound: journals[-1].append(EVENT))

    def access(count):
        with broker.client(), broker.operation():
            def validate():
                journals[-1].check(expected_count=count, expected_run_ref=scope.run)
                return True

            execute(scope, evidence, validate, perform, verify_native=lambda proof, bound: True)

    access(0)
    perform.assert_called_once_with(scope)
    path, = directory.iterdir()
    path.unlink()
    path.write_bytes(b'{"version":1')
    with pytest.raises(PermissionError):
        access(1)
    assert len(journals) == 2
    perform.assert_called_once_with(scope)
    assert snapshot(directory) == {path: b'{"version":1'}


def test_valid_event_behind_symlink_is_rejected(tmp_path):
    directory = tmp_path / "events"
    directory.mkdir()
    journal = checked(directory)
    journal.append(EVENT)
    journal.close()
    path, = directory.iterdir()
    target = path.rename(tmp_path / "outside")
    path.symlink_to(target)
    before = target.read_bytes()
    assert_blocked(directory)
    assert path.is_symlink() and target.read_bytes() == before


def test_stale_writer_cannot_replace_existing_file(tmp_path):
    stale = checked(tmp_path)
    current = checked(tmp_path)
    current.append(PENDING)
    current.close()
    before = snapshot(tmp_path)
    with pytest.raises((JournalError, OSError)):
        stale.append(EVENT)
    assert snapshot(tmp_path) == before
    stale.close()


def test_collision_at_atomic_publication_keeps_winner_until_reconciliation(tmp_path, monkeypatch):
    winner = tmp_path / "winner"
    winner.write_text(json.dumps({"version": 1, "profile": "itdesign", "data": PENDING}), encoding="utf-8")
    original = winner.read_bytes()
    directory = tmp_path / "events"
    directory.mkdir()
    journal = checked(directory)
    link = os.link

    def collide(src, dst, **kwargs):
        link(winner, dst, dst_dir_fd=kwargs.get("dst_dir_fd"))
        winner.unlink()
        link(src, dst, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "link", collide)
        with pytest.raises((JournalError, OSError)):
            journal.append(EVENT)
    assert not winner.exists()
    assert list(snapshot(directory).values()) == [original]
    with pytest.raises(JournalError):
        journal.append(EVENT)
    assert journal.check() == [PENDING]
    journal.close()


@pytest.mark.parametrize("failure", ["file", "published", "directory"])
def test_io_failure_stops_writes_until_reconciled(tmp_path, monkeypatch, failure):
    journal = checked(tmp_path)
    journal.append(PENDING)
    before = snapshot(tmp_path)
    sync, link = os.fsync, os.link
    steps = []

    def observe(step):
        steps.append(step)
        if step == failure:
            raise OSError("injected I/O failure")

    def sync_file(fd):
        info = os.fstat(fd)
        if stat.S_ISDIR(info.st_mode):
            observe("directory")
        else:
            # A separate reader cannot see bytes still buffered by the writer.
            path, = (p for p in tmp_path.iterdir() if os.path.samestat(p.stat(), info))
            assert json.loads(path.read_text(encoding="utf-8")) == {"version": 1, "profile": "itdesign", "data": EVENT}
            observe("file")
        sync(fd)

    def publish(*args, **kwargs):
        link(*args, **kwargs)
        observe("published")

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", sync_file)
        patch.setattr(os, "link", publish)
        with pytest.raises((JournalError, OSError)):
            journal.append(EVENT)
    order = ["file", "published", "directory"]
    expected = order[:order.index(failure) + 1]
    assert steps[:len(expected)] == expected
    with pytest.raises(JournalError):
        journal.append(EVENT)
    journal.close()
    restarted = Journal(tmp_path, profile="itdesign")
    with pytest.raises(JournalError):
        restarted.append(EVENT)
    assert restarted.check() == ([PENDING] if failure == "file" else [PENDING, EVENT])
    assert before.items() <= snapshot(tmp_path).items()
    restarted.close()
