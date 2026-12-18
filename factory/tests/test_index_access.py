"""T-01/T-03/T-09: short profile and project locks in a provisioned test store."""
from contextlib import contextmanager
from dataclasses import replace
import errno
import fcntl
from multiprocessing import get_context
import os
from unittest.mock import Mock, call

import pytest

from broker_access import Evidence, Scope
from broker_storage import identity
from index_access import IndexAccess, IndexBusy, IndexErrorBase


SCOPE = Scope("cli", "update", "github.com", 101, "ab" * 16, profile="itdesign")
OTHER = replace(SCOPE, profile="themattcode")
HOST = replace(SCOPE, host="github.example")
LOCK_HOST = replace(SCOPE, host="index.lock")
REPO = replace(SCOPE, repo_id=202)
PROFILE = "itdesign/index.lock"
PROJECT = "itdesign/projects/github.com/101/allocation.lock"


def proof(scope):
    return Evidence(scope.client, broker_verified=True, isolated=True, lock_held=True,
                    grant=scope, recipient="local", session="session-1")


def trusted_id(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        return identity(fd, lock=path.is_file())
    finally:
        os.close(fd)


@pytest.fixture
def store(tmp_path):
    root = tmp_path.resolve() / "store"
    root.mkdir(mode=0o700)
    for scope in (SCOPE, OTHER, HOST, LOCK_HOST, REPO):
        profile = root / scope.profile
        projects = profile / "projects"
        project = projects / scope.host / str(scope.repo_id)
        for directory in (profile, projects, project.parent, project):
            directory.mkdir(mode=0o700, exist_ok=True)
        for path in (profile / "index.lock", project / "allocation.lock"):
            path.touch(mode=0o600)
    ids = {p.relative_to(root).as_posix(): trusted_id(p) for p in root.rglob("*")}
    return root, trusted_id(root), ids


def execute(access, kind, scope=SCOPE, check=lambda _: True, perform=lambda _: "ok"):
    return access.execute(scope, proof(scope), kind=kind, check=check, perform=perform)


def _probe(path, pipe):
    with path.open("rb+") as stream:
        pipe.send(identity(stream.fileno(), lock=True))
        while pipe.poll(10):
            command = pipe.recv()
            if command == "stop":
                return
            try:
                flags = fcntl.LOCK_UN if command == "release" else fcntl.LOCK_EX | fcntl.LOCK_NB
                fcntl.flock(stream, flags)
                pipe.send("free" if command == "release" else "held")
            except BlockingIOError:
                pipe.send("busy")


@contextmanager
def preopened(store, key):
    ctx = get_context("spawn")
    local, remote = ctx.Pipe()
    child = ctx.Process(target=_probe, args=(store[0] / key, remote))
    child.start()

    def expect(command, expected):
        if command:
            local.send(command)
        assert local.poll(5) and local.recv() == expected

    try:
        expect(None, store[2][key])
        yield expect
    finally:
        local.send("stop")
        child.join(5)
        if child.is_alive():
            child.kill()
            child.join()
        local.close()
        remote.close()
        assert child.exitcode == 0


@pytest.mark.parametrize("kind,key", [
    ("profile", PROFILE), ("project", PROJECT), ("both", PROFILE), ("both", PROJECT),
])
def test_preopened_descriptor_excludes_during_check_action_and_retry(store, kind, key):
    assert issubclass(IndexBusy, IndexErrorBase)
    access = IndexAccess(*store, lambda *_: True)
    events = []
    with preopened(store, key) as probe:
        def observe(scope):
            probe("try", "busy")
            events.append(scope)
            return True

        assert execute(access, kind, check=observe, perform=observe) is True
        assert events == [SCOPE, SCOPE]
        probe("try", "held")
        check, perform = Mock(return_value=True), Mock()
        clone = replace(SCOPE, run="cd" * 16)
        with pytest.raises(IndexBusy):
            execute(access, kind, clone, check, perform)
        check.assert_not_called()
        perform.assert_not_called()
        # A partial acquisition must have released the other lock.
        assert execute(access, "project" if key == PROFILE else "profile") == "ok"
        assert execute(access, "both", OTHER) == "ok"
        for scope in (HOST, REPO):
            assert execute(access, "project", scope) == "ok"
        probe("release", "free")
        check.return_value = False
        with pytest.raises(PermissionError):
            execute(access, kind, clone, check, perform)
        check.assert_called_once_with(clone)
        perform.assert_not_called()
        check.return_value = True
        execute(access, kind, clone, check, perform)
        assert check.call_args_list == [call(clone)] * 2
        perform.assert_called_once_with(clone)
        assert execute(IndexAccess(*store, lambda *_: True), kind) == "ok"
        probe("try", "held")
        assert trusted_id(store[0] / key) == store[2][key]


def _index_controller(store, kind, pipe):
    access = IndexAccess(*store, lambda *_: True)
    with pytest.raises(IndexBusy):
        execute(access, kind)
    pipe.send("busy")
    assert pipe.poll(5) and pipe.recv() == "retry"

    def hold(scope):
        pipe.send("held")
        assert pipe.poll(5) and pipe.recv() == "release"

    execute(access, kind, perform=hold)


@pytest.mark.parametrize("kind,key", [("profile", PROFILE), ("project", PROJECT)])
def test_controller_restart_preserves_exclusion_on_original_descriptor(store, kind, key):
    ctx = get_context("spawn")
    path = store[0] / key
    with path.open("rb+") as original:
        initial = os.fstat(original.fileno())
        for _ in range(2):
            fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
            local, remote = ctx.Pipe()
            child = ctx.Process(target=_index_controller, args=(store, kind, remote))
            child.start()
            try:
                assert local.poll(5) and local.recv() == "busy"
                fcntl.flock(original, fcntl.LOCK_UN)
                local.send("retry")
                assert local.poll(5) and local.recv() == "held"
                assert os.path.samestat(initial, path.stat())
                with pytest.raises(BlockingIOError):
                    fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
                local.send("release")
                child.join(5)
                assert child.exitcode == 0
            finally:
                if child.is_alive():
                    child.kill()
                    child.join()
                local.close()
                remote.close()
            assert os.path.samestat(initial, path.stat())
            assert trusted_id(path) == store[2][key]


def test_host_named_index_lock_is_independent_of_profile_lock(store):
    access = IndexAccess(*store, lambda *_: True)
    with preopened(store, PROFILE) as probe:
        probe("try", "held")
        assert execute(access, "project", LOCK_HOST) == "ok"
        probe("release", "free")
    assert execute(access, "both", LOCK_HOST) == "ok"


def test_lock_order_and_native_checks(store, monkeypatch):
    steps = []
    original = fcntl.flock

    def observe(fd, flags):
        if flags & fcntl.LOCK_EX:
            assert flags & fcntl.LOCK_NB
            steps.append(identity(fd, lock=True))
        return original(fd, flags)

    def verify(evidence, scope):
        assert (evidence, scope) == (proof(SCOPE), SCOPE)
        steps.append("verified")
        return True

    monkeypatch.setattr(fcntl, "flock", observe)
    access = IndexAccess(*store, verify)
    execute(access, "both", check=lambda _: steps.append("check") is None,
            perform=lambda _: steps.append("perform"))
    assert steps == ["verified", store[2][PROFILE], store[2][PROJECT],
                     "verified", "check", "verified", "perform"]


@pytest.mark.parametrize("failed", [1, 2, 3])
def test_expired_rights_deny_and_release(store, failed, monkeypatch):
    verify = Mock(side_effect=[True] * (failed - 1) + [False])
    check, perform = Mock(return_value=True), Mock()
    with monkeypatch.context() as patch:
        if failed == 1:
            patch.setattr(os, "open", Mock(side_effect=AssertionError("premature access")))
        with pytest.raises(PermissionError):
            execute(IndexAccess(*store, verify), "both", check=check, perform=perform)
    assert verify.call_count == failed
    assert check.call_count == int(failed == 3)
    perform.assert_not_called()
    assert execute(IndexAccess(*store, lambda *_: True), "both") == "ok"


@pytest.mark.parametrize("scope, evidence", [
    (SCOPE, None),
    (SCOPE, proof(REPO)),
    (SCOPE, replace(proof(SCOPE), recipient="claude")),
    (replace(SCOPE, action="initialize"), proof(replace(SCOPE, action="initialize"))),
])
def test_wrong_grant_denied_before_open(store, scope, evidence, monkeypatch):
    check, perform = Mock(return_value=True), Mock()
    opened = Mock(side_effect=AssertionError("unauthorized index access"))
    with monkeypatch.context() as patch:
        patch.setattr(os, "open", opened)
        with pytest.raises(PermissionError):
            IndexAccess(*store, lambda *_: True).execute(
                scope, evidence, kind="both", check=check, perform=perform)
    opened.assert_not_called()
    check.assert_not_called()
    perform.assert_not_called()


@pytest.mark.parametrize("stage, error", [("check", PermissionError), ("perform", RuntimeError)])
def test_callback_error_releases_both_locks_without_disclosing_details(store, stage, error):
    access = IndexAccess(*store, lambda *_: True)
    check, perform = Mock(return_value=True), Mock()
    (check if stage == "check" else perform).side_effect = ValueError("private detail")
    with pytest.raises(error) as failure:
        execute(access, "both", check=check, perform=perform)
    assert "private detail" not in str(failure.value)
    check.assert_called_once_with(SCOPE)
    assert perform.call_count == int(stage == "perform")
    assert execute(access, "both") == "ok"


@pytest.mark.parametrize("key", [PROFILE, PROJECT])
def test_replacement_during_second_verification_blocks_check_and_releases_both(store, key):
    path = store[0] / key
    check, perform = Mock(return_value=True), Mock()
    with (store[0] / PROFILE).open("rb+") as profile, (store[0] / PROJECT).open("rb+") as project:
        def verify(evidence, scope):
            if native.call_count == 2:
                for original in (profile, project):
                    with pytest.raises(BlockingIOError):
                        fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
                path.rename(path.with_suffix(".old"))
                path.touch(mode=0o600)
            return True

        native = Mock(side_effect=verify)
        with pytest.raises(IndexErrorBase) as failure:
            execute(IndexAccess(*store, native), "both", check=check, perform=perform)
        assert not isinstance(failure.value, IndexBusy)
        assert trusted_id(path) != store[2][key]
        check.assert_not_called()
        perform.assert_not_called()
        assert native.call_count == 2
        for original in (profile, project):
            fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)


@pytest.mark.parametrize("key", [PROFILE, PROJECT])
def test_replacement_during_check_stops_before_action(store, key):
    path = store[0] / key
    old = path.with_suffix(".old")
    perform = Mock()

    def replace_lock(scope):
        path.rename(old)
        path.touch(mode=0o600)
        return True

    with pytest.raises(IndexErrorBase) as failure:
        execute(IndexAccess(*store, lambda *_: True), "both", check=replace_lock, perform=perform)
    assert not isinstance(failure.value, IndexBusy)
    assert trusted_id(old) == store[2][key]
    perform.assert_not_called()


@pytest.mark.parametrize("kind", ["", "Both", "unknown", None])
def test_unknown_kind_cannot_bypass_locks(store, kind):
    check, perform = Mock(return_value=True), Mock()
    with pytest.raises((IndexErrorBase, PermissionError, ValueError)):
        execute(IndexAccess(*store, lambda *_: True), kind, check=check, perform=perform)
    check.assert_not_called()
    perform.assert_not_called()


@pytest.mark.parametrize("result", [None, 1, "true"])
def test_check_requires_explicit_true(store, result):
    perform = Mock()
    with pytest.raises(PermissionError):
        execute(IndexAccess(*store, lambda *_: True), "both", check=lambda _: result, perform=perform)
    perform.assert_not_called()


@pytest.mark.parametrize("key", [PROFILE, PROJECT])
def test_technical_lock_failure_is_not_contention(store, key, monkeypatch):
    access = IndexAccess(*store, lambda *_: True)
    check, perform = Mock(return_value=True), Mock()
    original = fcntl.flock

    def fail(fd, flags):
        if flags & fcntl.LOCK_EX and identity(fd, lock=True) == store[2][key]:
            raise OSError(errno.ENOLCK, "No locks available")
        return original(fd, flags)

    with monkeypatch.context() as patch:
        patch.setattr(fcntl, "flock", fail)
        with pytest.raises(IndexErrorBase) as failure:
            execute(access, "both", check=check, perform=perform)
    assert not isinstance(failure.value, IndexBusy)
    check.assert_not_called()
    perform.assert_not_called()
    assert execute(access, "both") == "ok"


@pytest.mark.parametrize("key", [".", PROFILE, PROJECT, "itdesign", "itdesign/projects",
                                 "itdesign/projects/github.com", "itdesign/projects/github.com/101"])
@pytest.mark.parametrize("damage", ["missing", "replacement", "exposed", "symlink"])
def test_untrusted_path_blocks_without_repair(store, key, damage):
    root, _, _ = store
    path = root / key
    access = IndexAccess(*store, lambda *_: True)
    if damage == "exposed":
        path.chmod(path.stat().st_mode | 0o040)
    else:
        saved = path.rename(root.parent / "saved")
        if damage == "symlink":
            path.symlink_to(saved, target_is_directory=saved.is_dir())
        elif damage == "replacement":
            if saved.is_file():
                path.touch(mode=0o600)
            else:
                path.mkdir(mode=0o700)
                for child in saved.iterdir():
                    child.rename(path / child.name)

    def snapshot():
        return {p: (p.lstat().st_ino, p.lstat().st_mode, p.lstat().st_size)
                for p in root.parent.rglob("*")}

    before = snapshot()
    check, perform = Mock(return_value=True), Mock()
    with pytest.raises(IndexErrorBase) as error:
        execute(access, "both", check=check, perform=perform)
    assert not isinstance(error.value, IndexBusy)
    check.assert_not_called()
    perform.assert_not_called()
    assert snapshot() == before
