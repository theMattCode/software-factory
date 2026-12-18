"""T-02 / ADR-0019: the trusted local controller serializes rule decisions."""
from contextlib import contextmanager
from dataclasses import replace
import errno
import fcntl
from multiprocessing import get_context
import os
import sys
from unittest.mock import Mock

import pytest

from broker_mappings import MappingError
from broker_storage import identity
from rule_access import RuleAccess, RuleBusy
from workspace_target import Target


TARGET = Target("github.com", 101, "acme", "frontend", "main", owner_type="Organization", owner_id=501)
SIBLING = replace(TARGET, repo_id=202, name="backend")
OTHER = replace(TARGET, repo_id=303, owner="other", owner_id=502)


@pytest.fixture
def provisioned(tmp_path):
    root = tmp_path.resolve() / "store"
    root.mkdir(mode=0o700)
    lock, directory = root / "rules.lock", root / "mappings"
    lock.touch(mode=0o600)
    directory.mkdir(mode=0o700)

    def trusted_id(path):
        fd = os.open(path, os.O_RDONLY)
        try:
            return identity(fd, lock=path == lock)
        finally:
            os.close(fd)

    return root, trusted_id(root), trusted_id(lock), trusted_id(directory)


def _controller(args, phase, pipe):
    """Stop once at the actual storage operation, inside a fresh process."""
    armed = True

    def observe(event, values):
        nonlocal armed
        if armed and event in ({"os.listdir", "os.scandir"} if phase == "read" else {"os.link"}):
            armed = False
            pipe.send("inside")
            assert pipe.poll(10) and pipe.recv() == "resume"

    store = RuleAccess(*args)
    sys.addaudithook(observe)
    if phase == "read":
        assert store.lookup(TARGET).profile == "themattcode"
    else:
        store.add(SIBLING, "org", "itdesign")
    assert not armed


@contextmanager
def paused_controller(args, phase):
    ctx = get_context("spawn")
    local, remote = ctx.Pipe()
    child = ctx.Process(target=_controller, args=(args, phase, remote))
    with local, remote:
        child.start()
        try:
            assert local.poll(5) and local.recv() == "inside"
            yield
        finally:
            local.send("resume")
            child.join(5)
            if child.is_alive():
                child.kill()
                child.join()
            assert child.exitcode == 0


def test_preopened_lock_excludes_readers_and_writers_across_restarts(provisioned):
    root, _, lock_id, _ = provisioned
    path = root / "rules.lock"
    access = RuleAccess(*provisioned)
    access.add(TARGET, "repo", "themattcode")
    assert access.lookup(SIBLING).profile is None
    assert issubclass(RuleBusy, MappingError)
    with path.open("rb+") as original:
        for phase in ("read", "publish"):
            with paused_controller(provisioned, phase):
                with pytest.raises(BlockingIOError):
                    fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with pytest.raises(RuleBusy):
                    access.lookup(TARGET)
                with pytest.raises(RuleBusy):
                    access.add(OTHER, "repo", "themattcode")
            assert os.path.samestat(path.stat(), os.fstat(original.fileno()))
            assert identity(original.fileno(), lock=True) == lock_id
            fcntl.flock(original, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                with pytest.raises(RuleBusy):
                    RuleAccess(*provisioned).lookup(TARGET)
            finally:
                fcntl.flock(original, fcntl.LOCK_UN)

    conflict = access.lookup(TARGET)
    assert (conflict.repo_profile, conflict.org_profile) == ("themattcode", "itdesign")
    assert conflict.profile is None and conflict.engine is None
    with pytest.raises(MappingError) as error:
        access.add(SIBLING, "repo", "themattcode")
    assert not isinstance(error.value, RuleBusy)
    access.add(OTHER, "repo", "themattcode")
    fresh = RuleAccess(*provisioned)
    assert fresh.lookup(OTHER).profile == "themattcode"
    assert fresh.lookup(SIBLING).profile == "itdesign"
    choice = ("run-1", TARGET.host, TARGET.repo_id, "itdesign")
    assert fresh.lookup(TARGET, run="run-1", choice=choice).engine == "codex"
    assert fresh.lookup(TARGET, run="run-2").profile is None


def snapshot(directory):
    return {p: (p.lstat().st_ino, p.lstat().st_mode, p.read_bytes() if p.is_file() else None)
            for p in directory.rglob("*")}


@pytest.mark.parametrize("operation", ["lookup", "add"])
def test_flock_failure_is_not_contention_and_allows_later_access(provisioned, monkeypatch, operation):
    access = RuleAccess(*provisioned)
    access.add(TARGET, "repo", "itdesign")
    before = snapshot(provisioned[0])
    failure = Mock(side_effect=OSError(errno.ENOLCK, "No locks available"))
    with monkeypatch.context() as patch:
        patch.setattr(fcntl, "flock", failure)
        with pytest.raises(MappingError) as error:
            if operation == "lookup":
                access.lookup(TARGET)
            else:
                access.add(OTHER, "repo", "themattcode")
    failure.assert_called_once()
    assert not isinstance(error.value, RuleBusy)
    assert snapshot(provisioned[0]) == before
    assert access.lookup(TARGET).profile == "itdesign"
    access.add(OTHER, "repo", "themattcode")
    assert access.lookup(OTHER).profile == "themattcode"


@pytest.mark.parametrize("part", [".", "rules.lock", "mappings"])
@pytest.mark.parametrize("damage", ["missing", "replacement", "exposed", "symlink"])
def test_unsafe_or_missing_store_is_never_repaired(provisioned, part, damage):
    root = provisioned[0]
    path = root / part
    access = RuleAccess(*provisioned)
    if damage == "exposed":
        path.chmod(path.stat().st_mode | 0o040)
    else:
        displaced = path.rename(root.parent / "displaced")
        if damage == "replacement":
            if displaced.is_file():
                path.touch(mode=0o600)
            else:
                path.mkdir(mode=0o700)
                if path == root:
                    # Preserve both child identities to isolate the root check.
                    for child in displaced.iterdir():
                        child.rename(root / child.name)
        elif damage == "symlink":
            path.symlink_to(displaced, target_is_directory=displaced.is_dir())

    before = snapshot(root.parent)
    for operation in (lambda: access.lookup(TARGET), lambda: access.add(TARGET, "repo", "itdesign")):
        with pytest.raises(MappingError) as error:
            operation()
        assert not isinstance(error.value, RuleBusy)
        assert snapshot(root.parent) == before
