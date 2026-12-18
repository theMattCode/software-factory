"""T-01/T-08: synthetic subprocesses, not a native authorization or app acceptance."""
from dataclasses import replace
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import traceback
from unittest.mock import Mock, call

import pytest

from app_session import AppSession
from broker_access import Evidence, Scope, execute


SCOPE = Scope("cli", "update", "github.com", 101, "ab" * 16, profile="itdesign")
RIGHTS = b"a" * 32
UNCLEAR_END = "Ende der App-Sitzung nicht bestätigt."
PAYLOAD = "Auftrag für den Parser\n".encode() + b"\x00"
PYTHON = (sys.executable, "-I", "-S", "-B", "-c")
WAIT = PYTHON + ("import sys; sys.stdin.buffer.read()",)


def synthetic_end(pid, evidence, scope):
    return True


def current_journal():
    return True


@pytest.fixture
def no_writes(monkeypatch):
    write = Mock(wraps=os.write)
    monkeypatch.setattr(os, "write", write)
    yield
    write.assert_not_called()


def proof(scope=SCOPE, recipient="codex"):
    return Evidence(scope.client, broker_verified=True, isolated=True, lock_held=True,
                    grant=scope, recipient=recipient, session="session-1")


@pytest.fixture
def dirs(tmp_path):
    work, home = (tmp_path.resolve() / name for name in ("work", "home"))
    for directory in (work, home):
        directory.mkdir(mode=0o700)
    return work, home


def wait_for(predicate):
    deadline = time.monotonic() + 5
    while not predicate():
        assert time.monotonic() < deadline, "synthetic app did not reach checkpoint"
        time.sleep(0.01)


def assert_reaped(pid):
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


# The grandchild deliberately requests inheritance of every available descriptor.
REPORT = """
import json, os, sys
fds = []
for number in map(int, sys.argv[1:3]):
    try:
        info = os.fstat(number)
    except OSError:
        continue
    fds.append([info.st_dev, info.st_ino])
report = dict(pid=os.getpid(), parent=os.getppid(), env=dict(os.environ),
              args=sys.argv[1:], fds=fds, cwd=os.getcwd())
"""
APP = REPORT + """
import subprocess
from pathlib import Path
report["input"] = sys.stdin.buffer.read().hex()
child = subprocess.check_output([sys.executable, "-I", "-S", "-B", "-c", sys.argv[3],
                                 *sys.argv[1:]], close_fds=False)
report["child"] = json.loads(child)
print("untrusted-output", flush=True)
print("untrusted-error", file=sys.stderr, flush=True)
Path("tmp").write_text(json.dumps(report))
Path("tmp").rename("ready")
sys.stdin.buffer.read()
import time
time.sleep(30)
"""


@pytest.mark.parametrize("recipient,profile", [("codex", "itdesign"), ("claude", "themattcode")])
def test_private_channels_exact_payload_and_no_inherited_authority(
        dirs, tmp_path, monkeypatch, capfd, recipient, profile):
    work, home = dirs
    scope = replace(SCOPE, profile=profile)
    evidence = proof(scope, recipient)
    observe = Mock(return_value=RIGHTS)
    monkeypatch.setenv("SYNTHETIC_TOKEN", "private-control")
    spawn = Mock(wraps=subprocess.Popen)
    monkeypatch.setattr(subprocess, "Popen", spawn)
    with (tmp_path / "record").open("w+b") as record, (tmp_path / "journal").open("w+b") as journal:
        protected = []
        for stream in (record, journal):
            stream.write(b"private-control")
            stream.flush()
            stream.seek(0)
            os.set_inheritable(stream.fileno(), True)
            info = os.fstat(stream.fileno())
            protected.append([info.st_dev, info.st_ino])
        args = (str(record.fileno()), str(journal.fileno()), REPORT + "print(json.dumps(report))",
                "literal $(touch unexpected)")
        session = AppSession(scope, evidence, PYTHON + (APP, *args), work, home, observe, confirm_end=synthetic_end)
        assert session.verify_native(evidence, scope) is False
        with pytest.raises(PermissionError):
            session.send(PAYLOAD, check=current_journal)
        with session:
            pid = observe.call_args.args[0]
            assert pid > 0 and pid != os.getpid()
            observe.assert_called_once_with(pid, evidence, scope)
            execute(scope, evidence, lambda: True, lambda _: session.send(PAYLOAD, check=current_journal),
                    verify_native=session.verify_native)
            assert observe.call_args_list == [call(pid, evidence, scope)] * 5
            wait_for((work / "ready").exists)
            with pytest.raises(PermissionError):
                session.send(b"again", check=current_journal)
        assert_reaped(pid)
        assert session.verify_native(evidence, scope) is False
        with pytest.raises(PermissionError):
            session.send(PAYLOAD, check=current_journal)
        with pytest.raises(PermissionError):
            with session:
                pytest.fail("session reused")
        assert record.read() == journal.read() == b"private-control"

    spawn.assert_called_once()
    options = spawn.call_args.kwargs
    assert not options.get("shell", False)
    assert set(options["env"]) == {"HOME", "PATH", "LC_ALL"}
    data = json.loads((work / "ready").read_text())
    assert data["pid"] == pid and data["parent"] == os.getpid()
    assert data["child"]["parent"] == pid
    assert bytes.fromhex(data["input"]) == PAYLOAD
    for report in (data, data["child"]):
        assert report["args"] == list(args) and report["cwd"] == str(work)
        # macOS adds this variable during interpreter startup, after exec.
        assert set(report["env"]) - {"__CF_USER_TEXT_ENCODING"} == {"HOME", "PATH", "LC_ALL"}
        assert report["env"]["HOME"] == str(home)
        assert all(pair not in protected for pair in report["fds"])
    assert "private-control" not in json.dumps(data)
    assert not (work / "unexpected").exists()
    assert capfd.readouterr() == ("", "")


@pytest.mark.parametrize("bad", [None, True, "a" * 32, b"a" * 31, b"a" * 33,
                                 bytearray(RIGHTS), OSError("private-control")])
def test_invalid_initial_observation_reaps_process(dirs, bad, no_writes):
    observe = Mock(side_effect=[bad])
    with pytest.raises(PermissionError) as error:
        with AppSession(SCOPE, proof(), WAIT, *dirs, observe, confirm_end=synthetic_end):
            pytest.fail("invalid native observation accepted")
    assert "private-control" not in str(error.value)
    assert_reaped(observe.call_args.args[0])


@pytest.mark.parametrize("failure", [None, b"b" * 32, RuntimeError("private-control")])
@pytest.mark.parametrize("operation", ["verify", "send"])
def test_failed_recheck_permanently_revokes_session(dirs, operation, failure, no_writes):
    observe = Mock(side_effect=[RIGHTS, failure, RIGHTS, RIGHTS])
    with AppSession(SCOPE, proof(), WAIT, *dirs, observe, confirm_end=synthetic_end) as session:
        if operation == "verify":
            assert session.verify_native(proof(), SCOPE) is False
        else:
            with pytest.raises(PermissionError) as error:
                session.send(PAYLOAD, check=current_journal)
            assert "private-control" not in str(error.value)
        assert observe.call_count == 2
        assert session.verify_native(proof(), SCOPE) is False
        with pytest.raises(PermissionError):
            session.send(PAYLOAD, check=current_journal)
    assert_reaped(observe.call_args.args[0])


@pytest.mark.parametrize("scope,evidence", [
    (SCOPE, replace(proof(), session="other")),
    (replace(SCOPE, run="cd" * 16), proof()),
    (SCOPE, replace(proof(), grant=replace(SCOPE, repo_id=202))),
])
def test_live_session_is_bound_to_original_evidence_and_scope(dirs, scope, evidence, no_writes):
    with AppSession(SCOPE, proof(), WAIT, *dirs, lambda *_: RIGHTS, confirm_end=synthetic_end) as session:
        assert session.verify_native(evidence, scope) is False


def test_controller_pid_change_invalidates_session(dirs, monkeypatch, no_writes):
    with AppSession(SCOPE, proof(), WAIT, *dirs, lambda *_: RIGHTS, confirm_end=synthetic_end) as session:
        other = os.getpid() + 1
        with monkeypatch.context() as patch:
            patch.setattr(os, "getpid", lambda: other)
            assert session.verify_native(proof(), SCOPE) is False
            with pytest.raises(PermissionError):
                session.send(PAYLOAD, check=current_journal)


def test_exited_process_cannot_authorize_work(dirs):
    observe = Mock(return_value=RIGHTS)
    with AppSession(SCOPE, proof(), WAIT, *dirs, observe, confirm_end=synthetic_end) as session:
        session.send(PAYLOAD, check=current_journal)
        wait_for(lambda: not session.verify_native(proof(), SCOPE))
        assert session.verify_native(proof(), SCOPE) is False
    assert_reaped(observe.call_args.args[0])


@pytest.mark.parametrize("case", [
    "local", "service", "initialize", "wrong-profile", "grant", "unverified",
    "relative-program", "relative-work", "alias", "symlink", "exposed", "missing",
    "nonempty-work", "nonempty-home", "no-lock", "nonbool-lock",
])
def test_rejected_before_spawn(dirs, case, monkeypatch, no_writes):
    work, home = dirs
    scope, evidence, command = SCOPE, proof(), WAIT
    if case in ("service", "initialize"):
        scope = replace(scope, **({"client": "service"} if case == "service" else {"action": case}))
        evidence = proof(scope, "service" if case == "service" else "codex")
    elif case in ("no-lock", "nonbool-lock"):
        evidence = replace(evidence, lock_held=False if case == "no-lock" else 1)
    elif case == "local":
        evidence = proof(recipient="local")
    elif case == "wrong-profile":
        evidence = proof(recipient="claude")
    elif case == "grant":
        evidence = replace(evidence, grant=replace(scope, repo_id=202))
    elif case == "unverified":
        evidence = replace(evidence, isolated=False)
    elif case == "relative-program":
        command = ("python3", *WAIT[1:])
    elif case == "relative-work":
        work = Path("work")
    elif case == "alias":
        home = work
    elif case == "symlink":
        home.symlink_to(home.rename(home.with_name("real")))
    elif case == "exposed":
        work.chmod(0o750)
    elif case == "missing":
        home.rmdir()
    elif case in ("nonempty-work", "nonempty-home"):
        directory = work if case == "nonempty-work" else home
        (directory / ".existing").write_bytes(b"private-control")
    spawn = Mock(side_effect=AssertionError("unauthorized process"))
    monkeypatch.setattr(subprocess, "Popen", spawn)
    observe = Mock(return_value=RIGHTS)
    with pytest.raises(PermissionError):
        with AppSession(scope, evidence, command, work, home, observe, confirm_end=synthetic_end):
            pytest.fail("invalid context")
    spawn.assert_not_called()
    observe.assert_not_called()


@pytest.mark.parametrize("index", [0, 1], ids=["work", "home"])
@pytest.mark.parametrize("operation", ["send", "verify"])
def test_directory_replacement_revokes_live_session(dirs, index, operation, monkeypatch):
    directory = dirs[index]
    with AppSession(SCOPE, proof(), WAIT, *dirs, lambda *_: RIGHTS, confirm_end=synthetic_end) as session:
        assert session.verify_native(proof(), SCOPE) is True
        original = directory.rename(directory.with_name("original"))
        directory.mkdir(mode=0o700)
        with monkeypatch.context() as patch:
            write = Mock(wraps=os.write)
            patch.setattr(os, "write", write)
            if operation == "verify":
                assert session.verify_native(proof(), SCOPE) is False
            else:
                with pytest.raises(PermissionError):
                    session.send(PAYLOAD, check=current_journal)
            directory.rmdir()
            original.rename(directory)
            assert session.verify_native(proof(), SCOPE) is False
            with pytest.raises(PermissionError):
                session.send(PAYLOAD, check=current_journal)
            write.assert_not_called()


@pytest.mark.parametrize("operation", ["send", "verify"])
def test_cleanup_failure_cannot_disclose_command_or_restore_access(dirs, operation, monkeypatch, no_writes):
    observe = Mock(side_effect=[RIGHTS, None, RIGHTS])
    real_wait = subprocess.Popen.wait
    reaped = []

    def fail_after_wait(process, *args, **kwargs):
        status = real_wait(process, *args, **kwargs)
        if not reaped:
            reaped.append(process.pid)
            raise subprocess.TimeoutExpired("private-control", 1)
        return status

    completed = Mock()
    with pytest.raises(PermissionError) as aborted:
        with AppSession(SCOPE, proof(), WAIT, *dirs, observe, confirm_end=synthetic_end) as session:
            pid = observe.call_args.args[0]
            monkeypatch.setattr(subprocess.Popen, "wait", fail_after_wait)
            if operation == "verify":
                assert session.verify_native(proof(), SCOPE) is False
            else:
                with pytest.raises(PermissionError) as error:
                    session.send(PAYLOAD, check=current_journal)
                assert "private-control" not in "".join(traceback.format_exception(error.value))
            assert session.verify_native(proof(), SCOPE) is False
            with pytest.raises(PermissionError):
                session.send(PAYLOAD, check=current_journal)
            completed()
    completed.assert_called_once_with()
    assert str(aborted.value) == UNCLEAR_END
    assert "private-control" not in "".join(traceback.format_exception(aborted.value))
    assert reaped == [pid]
    assert_reaped(pid)


def pipe_limit():
    read_fd, write_fd = os.pipe()
    try:
        return os.fpathconf(write_fd, "PC_PIPE_BUF")
    finally:
        os.close(read_fd)
        os.close(write_fd)


@pytest.mark.parametrize("extra", [0, 1])
def test_atomic_pipe_limit_or_no_delivery(dirs, extra, monkeypatch):
    payload = b"q" * (pipe_limit() + extra)
    command = PYTHON + ("import sys, pathlib; pathlib.Path('received').write_bytes(sys.stdin.buffer.read())",)
    write = Mock(wraps=os.write)
    received = dirs[0] / "received"
    with AppSession(SCOPE, proof(), command, *dirs, lambda *_: RIGHTS, confirm_end=synthetic_end) as session:
        with monkeypatch.context() as patch:
            patch.setattr(os, "write", write)
            if extra:
                with pytest.raises(PermissionError):
                    session.send(payload, check=current_journal)
                write.assert_not_called()
            else:
                session.send(payload, check=current_journal)
                write.assert_called_once()
                assert bytes(write.call_args.args[1]) == payload
                wait_for(lambda: received.exists() and received.read_bytes() == payload)
    if extra:
        assert not received.exists() or received.read_bytes() == b""


@pytest.mark.parametrize("options", [{}, {"confirm_end": None}, {"confirm_end": True}])
def test_end_verifier_is_mandatory_before_spawn(dirs, monkeypatch, options, no_writes):
    spawn = Mock(side_effect=AssertionError("unexpected spawn"))
    monkeypatch.setattr(subprocess, "Popen", spawn)
    with pytest.raises(PermissionError if options else (TypeError, PermissionError)):
        with AppSession(SCOPE, proof(), WAIT, *dirs, lambda *_: RIGHTS, **options):
            pytest.fail("no trusted end verifier")
    spawn.assert_not_called()


@pytest.mark.parametrize("result", [None, False, 1, "true", RuntimeError("private-control")])
def test_unconfirmed_end_is_reported_after_reaping(dirs, result):
    observe = Mock(return_value=RIGHTS)
    confirm = Mock(side_effect=[result])
    with pytest.raises(PermissionError) as error:
        with AppSession(SCOPE, proof(), WAIT, *dirs, observe, confirm_end=confirm):
            confirm.assert_not_called()
            pid = observe.call_args.args[0]
    confirm.assert_called_once_with(pid, proof(), SCOPE)
    assert_reaped(pid)
    assert str(error.value) == UNCLEAR_END
    assert "private-control" not in "".join(traceback.format_exception(error.value))


@pytest.mark.parametrize("stage", ["wait", "confirm_end"])
def test_handled_interrupt_during_revocation_still_reports_unclear_end(
        dirs, monkeypatch, no_writes, stage):
    observe = Mock(side_effect=[RIGHTS, None])
    real_wait = subprocess.Popen.wait
    interrupted = []

    def interrupt_wait(process, *args, **kwargs):
        status = real_wait(process, *args, **kwargs)
        if not interrupted:
            interrupted.append(process.pid)
            raise KeyboardInterrupt
        return status

    def confirm(pid, evidence, scope):
        assert_reaped(pid)
        if stage == "confirm_end":
            interrupted.append(pid)
            raise KeyboardInterrupt
        return True

    handled = False
    with pytest.raises(PermissionError) as error:
        with AppSession(SCOPE, proof(), WAIT, *dirs, observe, confirm_end=confirm) as session:
            pid = observe.call_args.args[0]
            if stage == "wait":
                monkeypatch.setattr(subprocess.Popen, "wait", interrupt_wait)
            with pytest.raises(KeyboardInterrupt):
                session.verify_native(proof(), SCOPE)
            handled = True
    assert handled and interrupted == [pid]
    assert_reaped(pid)
    assert str(error.value) == UNCLEAR_END


@pytest.mark.parametrize("result", [False, None, 1, "true", OSError("private-control")])
def test_send_needs_positive_journal_check(dirs, result, no_writes):
    check = Mock(side_effect=[result])
    with AppSession(SCOPE, proof(), WAIT, *dirs, lambda *_: RIGHTS, confirm_end=synthetic_end) as session:
        with pytest.raises(PermissionError) as error:
            session.send(PAYLOAD, check=check)
        check.assert_called_once_with()
        assert "private-control" not in "".join(traceback.format_exception(error.value))


@pytest.mark.parametrize("options", [{}, {"check": None}])
def test_send_cannot_skip_journal(dirs, options, no_writes):
    with AppSession(SCOPE, proof(), WAIT, *dirs, lambda *_: RIGHTS, confirm_end=synthetic_end) as session:
        with pytest.raises(PermissionError if options else (TypeError, PermissionError)):
            session.send(PAYLOAD, **options)


@pytest.mark.parametrize("revoked", [False, True])
def test_final_observation_after_check_precedes_any_write(dirs, monkeypatch, revoked):
    events = []
    original = os.write

    def observe(*args):
        events.append("observe")
        return None if revoked and "check" in events else RIGHTS

    def write(fd, data):
        events.append("write")
        return original(fd, data)

    def check():
        events.append("check")
        return True

    with AppSession(SCOPE, proof(), WAIT, *dirs, observe, confirm_end=synthetic_end) as session:
        monkeypatch.setattr(os, "write", write)
        if revoked:
            with pytest.raises(PermissionError):
                session.send(PAYLOAD, check=check)
        else:
            session.send(PAYLOAD, check=check)
    assert events == ["observe", "observe", "check", "observe"] + ([] if revoked else ["write"])


# The live child holds a kernel lock until exit, including if its parent exits first.
WORKER = """
import fcntl, os, time
from pathlib import Path
with open("alive", "w") as marker:
    fcntl.flock(marker, fcntl.LOCK_EX)
    path = Path("starting")
    path.write_text(str(os.getpid()))
    path.rename("running")
    time.sleep(20)
"""
LEADER = """
import subprocess, sys, time
from pathlib import Path
subprocess.Popen([sys.executable, "-I", "-S", "-c", sys.argv[1]],
                 start_new_session=sys.argv[2] == "separate")
if sys.argv[2] == "exited":
    while not Path("exit").exists():
        time.sleep(0.01)
else:
    time.sleep(20)
"""


def child_stopped(work):
    with (work / "alive").open("rb") as marker:
        try:
            fcntl.flock(marker, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
    return True


@pytest.mark.parametrize("mode", ["normal", "revoked", "exited", "separate"])
def test_end_covers_live_descendants_and_reports_unconfirmed_group(dirs, mode, no_writes):
    work, _ = dirs
    command = PYTHON + (LEADER, WORKER, mode)
    observe = Mock(return_value=RIGHTS)
    confirmations = []

    def confirm(pid, evidence, scope):
        assert_reaped(pid)
        if mode != "separate":
            wait_for(lambda: child_stopped(work))
        confirmations.append((pid, evidence, scope, child_stopped(work)))
        return confirmations[-1][-1]

    def exercise():
        with AppSession(SCOPE, proof(), command, *dirs, observe, confirm_end=confirm) as session:
            wait_for((work / "running").exists)
            leader = observe.call_args.args[0]
            child = int((work / "running").read_text())
            assert (os.getpgid(child) == os.getpgid(leader)) == (mode != "separate")
            assert not child_stopped(work)
            if mode == "exited":
                (work / "exit").touch()
                wait_for(lambda: not session.verify_native(proof(), SCOPE))
            elif mode == "revoked":
                observe.return_value = None
                assert session.verify_native(proof(), SCOPE) is False

    try:
        if mode == "separate":
            with pytest.raises(PermissionError) as error:
                exercise()
            assert str(error.value) == UNCLEAR_END
            assert str(work) not in str(error.value)
        else:
            exercise()
        assert confirmations == [(observe.call_args.args[0], proof(), SCOPE, mode != "separate")]
    finally:
        if (work / "running").exists() and not child_stopped(work):
            pid = int((work / "running").read_text())
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            wait_for(lambda: child_stopped(work))


def test_nested_send_from_journal_check_aborts_both_writes(dirs, no_writes):
    with AppSession(SCOPE, proof(), WAIT, *dirs, lambda *_: RIGHTS, confirm_end=synthetic_end) as session:
        def nested():
            with pytest.raises(PermissionError):
                session.send(b"nested", check=current_journal)
            return True

        check = Mock(side_effect=nested)
        with pytest.raises(PermissionError):
            session.send(PAYLOAD, check=check)
        check.assert_called_once_with()
