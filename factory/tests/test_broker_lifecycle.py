"""T-01: lifetime inside an already isolated host with a stable lock file."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import os
from pathlib import Path
import select
import subprocess
import sys
from threading import Barrier
from unittest.mock import Mock

import pytest

from broker_lifecycle import BrokerLifecycle


@pytest.fixture
def lock_path(tmp_path):
    path = tmp_path / "broker.lock"
    path.touch()
    return path


def locked_in_other_process(path):
    """Observe the kernel lock independently of the broker's bookkeeping."""
    probe = """
import fcntl, sys
with open(sys.argv[1], "r+b") as lock:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("busy")
    else:
        print("free")
"""
    result = subprocess.run([sys.executable, "-I", "-c", probe, path],
                            capture_output=True, text=True, timeout=5, check=True)
    assert result.stdout.strip() in {"busy", "free"}
    return result.stdout.strip() == "busy"


def test_first_client_opens_under_lock_and_last_disconnect_closes_before_unlock(lock_path):
    events = []
    inode = lock_path.stat().st_ino

    def open_journal():
        events.append(("open", locked_in_other_process(lock_path)))
        return Mock(close=lambda: events.append(("close", locked_in_other_process(lock_path))))

    broker = BrokerLifecycle(lock_path, open_journal)
    assert events == []
    assert not locked_in_other_process(lock_path)
    with broker.client():
        assert events == [("open", True)]
        assert locked_in_other_process(lock_path)
    assert events == [("open", True), ("close", True)]
    assert lock_path.stat().st_ino == inode
    assert not locked_in_other_process(lock_path)


def test_overlapping_clients_share_one_journal(lock_path):
    opener = Mock()
    broker = BrokerLifecycle(lock_path, opener)
    rendezvous = Barrier(2, timeout=5)

    def other_client():
        rendezvous.wait()
        with broker.client():
            rendezvous.wait()
            rendezvous.wait()

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(other_client)
        rendezvous.wait()
        with broker.client():
            rendezvous.wait()
            opener.assert_called_once_with()
            rendezvous.wait()
            future.result(timeout=5)
            opener.return_value.close.assert_not_called()
            assert locked_in_other_process(lock_path)
    opener.return_value.close.assert_called_once_with()
    assert not locked_in_other_process(lock_path)


def test_operations_outlive_last_client(lock_path):
    opener = Mock()
    broker = BrokerLifecycle(lock_path, opener)
    with ExitStack() as last, ExitStack() as first:
        with broker.client():
            first.enter_context(broker.operation())
            last.enter_context(broker.operation())
        assert locked_in_other_process(lock_path)
        first.close()
        opener.return_value.close.assert_not_called()
        assert locked_in_other_process(lock_path)
    opener.return_value.close.assert_called_once_with()
    assert not locked_in_other_process(lock_path)


def test_reconnecting_client_shares_running_operations_journal_and_lock(lock_path):
    opener = Mock()
    broker = BrokerLifecycle(lock_path, opener)
    with ExitStack() as running:
        with broker.client():
            running.enter_context(broker.operation())
        assert locked_in_other_process(lock_path)
        with broker.client():
            opener.assert_called_once_with()
            assert locked_in_other_process(lock_path)
            running.close()
            opener.return_value.close.assert_not_called()
            assert locked_in_other_process(lock_path)
    opener.return_value.close.assert_called_once_with()
    assert not locked_in_other_process(lock_path)


def test_operation_without_client_is_rejected(lock_path):
    opener = Mock()
    broker = BrokerLifecycle(lock_path, opener)
    with pytest.raises(RuntimeError):
        with broker.operation():
            pytest.fail("operation started without a client")
    opener.assert_not_called()
    assert not locked_in_other_process(lock_path)


@pytest.fixture
def start_child(lock_path):
    child = """
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from broker_lifecycle import BrokerLifecycle

def open_journal():
    print("open")
    return open(Path(sys.argv[2]).with_suffix(".journal"), "a")

try:
    with BrokerLifecycle(Path(sys.argv[2]), open_journal).client():
        print("active")
except BlockingIOError:
    print("busy")
"""
    scripts = Path(__file__).resolve().parents[1] / "scripts"

    def start_child():
        result = subprocess.run([sys.executable, "-I", "-c", child, scripts, lock_path],
                                text=True, capture_output=True, timeout=5, check=True)
        return result.stdout.splitlines()

    return start_child


def test_second_process_fails_promptly_then_can_start_after_release(lock_path, start_child):
    with BrokerLifecycle(lock_path, Mock()).client():
        assert start_child() == ["busy"]
        assert locked_in_other_process(lock_path)
    assert start_child() == ["open", "active"]
    assert not locked_in_other_process(lock_path)


def test_preopened_descriptor_and_restarted_process_share_one_lock(lock_path, start_child):
    contender = """
import fcntl, os, sys
with open(sys.argv[1], "r+b") as lock:
    for command in sys.stdin:
        try:
            flags = fcntl.LOCK_EX | fcntl.LOCK_NB if command == "try\\n" else fcntl.LOCK_UN
            fcntl.flock(lock, flags)
            status = "held" if flags != fcntl.LOCK_UN else "released"
        except BlockingIOError:
            status = "busy"
        info = os.fstat(lock.fileno())
        print(status, info.st_dev, info.st_ino, flush=True)
"""
    original = lock_path.stat()

    def exchange(command, expected):
        process.stdin.write(command + "\n")
        process.stdin.flush()
        assert select.select([process.stdout], [], [], 5)[0], "no lock response"
        assert process.stdout.readline().split() == [
            expected, str(original.st_dev), str(original.st_ino)]
        assert os.path.samestat(original, lock_path.stat())

    broker = BrokerLifecycle(lock_path, Mock())
    with ExitStack() as owner, subprocess.Popen(
        [sys.executable, "-I", "-c", contender, lock_path],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    ) as process:
        try:
            owner.enter_context(broker.client())
            exchange("try", "busy")
            owner.close()
            exchange("try", "held")
            assert start_child() == ["busy"]
            exchange("unlock", "released")
            assert start_child() == ["open", "active"]
            with broker.client():
                exchange("try", "busy")
            exchange("try", "held")
            assert start_child() == ["busy"]
            process.stdin.close()
            assert process.wait(timeout=5) == 0
        finally:
            if process.poll() is None:
                process.kill()
    assert os.path.samestat(original, lock_path.stat())
    assert not locked_in_other_process(lock_path)


@pytest.mark.parametrize("failure", ["open", "operation", "close"])
def test_failure_propagates_and_releases_lock(lock_path, failure):
    journal = Mock()
    opener = Mock(return_value=journal)
    error = OSError(failure)
    if failure == "open":
        opener.side_effect = error
    elif failure == "close":
        journal.close.side_effect = error
    broker = BrokerLifecycle(lock_path, opener)
    with pytest.raises(OSError) as exc:
        with broker.client():
            with broker.operation():
                if failure == "operation":
                    raise error
    assert exc.value is error
    opener.assert_called_once_with()
    if failure == "open":
        journal.close.assert_not_called()
    else:
        journal.close.assert_called_once_with()
    assert not locked_in_other_process(lock_path)


def test_lock_open_error_prevents_journal_access(tmp_path):
    opener = Mock()
    with pytest.raises(OSError):
        with BrokerLifecycle(tmp_path, opener).client():
            pytest.fail("directory cannot serve as lock file")
    opener.assert_not_called()


def test_openable_fifo_is_rejected_before_journal_access(tmp_path):
    fifo = tmp_path / "broker.fifo"
    os.mkfifo(fifo)
    os.close(os.open(fifo, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK))
    opener = Mock()
    with pytest.raises(OSError, match="reguläre Datei"):
        with BrokerLifecycle(fifo, opener).client():
            pytest.fail("FIFO cannot serve as lock file")
    opener.assert_not_called()
