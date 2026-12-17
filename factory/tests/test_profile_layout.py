"""T-01/T-09: physical run separation after independent authorization."""
from dataclasses import replace
import os
import stat
from unittest.mock import Mock

import pytest

from broker_access import Scope
from broker_journal import Journal, JournalError
from broker_lifecycle import BrokerLifecycle
from profile_layout import LayoutError, ProfileLayout


SCOPE = Scope("core", "update", "github.com", 101, "ab" * 16, profile="itdesign")
FIELDS = ("records", "journal", "lock", "cache", "temporary")
ERRORS = (LayoutError, OSError, ValueError)


@pytest.fixture
def root(tmp_path):
    directory = tmp_path.resolve() / "store"
    directory.mkdir(mode=0o700)
    return directory


def test_private_stable_paths_do_not_alias_across_scopes(root):
    layout = ProfileLayout(root)
    seen = set()
    for change in ({}, {"profile": "themattcode"}, {"host": "github.example"},
                   {"repo_id": 202}, {"run": "cd" * 16}):
        scope = replace(SCOPE, **change)
        paths = layout.for_run(scope)
        for field in FIELDS:
            path = getattr(paths, field)
            assert root in path.parents and path.resolve(strict=True) == path
            assert (path.is_file() if field == "lock" else path.is_dir())
            assert stat.S_IMODE(path.stat().st_mode) == (0o600 if field == "lock" else 0o700)
            assert path.stat().st_ino not in seen
            seen.add(path.stat().st_ino)
        inode = paths.lock.stat().st_ino
        reopened = ProfileLayout(root).for_run(scope)
        assert all(getattr(reopened, field) == getattr(paths, field) for field in FIELDS)
        assert reopened.lock.stat().st_ino == inode
    for directory in root.rglob("*"):
        if directory.is_dir():
            assert stat.S_IMODE(directory.stat().st_mode) == 0o700


@pytest.mark.parametrize("change", [
    {"profile": "../other"}, {"host": "../other"}, {"repo_id": True},
    {"run": None}, {"run": "cd" * 15}, {"run": "../other"},
])
def test_bad_identity_creates_no_run(root, change):
    with pytest.raises(ERRORS):
        ProfileLayout(root).for_run(replace(SCOPE, **change))
    assert not list(root.iterdir())


@pytest.mark.parametrize("field", [*FIELDS, "root"])
@pytest.mark.parametrize("damage", ["symlink", "exposed"])
def test_insecure_existing_path_is_rejected_without_repair(root, field, damage):
    paths = ProfileLayout(root).for_run(SCOPE)
    path = root if field == "root" else getattr(paths, field)
    if damage == "symlink":
        target = path.rename(root.parent / "outside")
        path.symlink_to(target, target_is_directory=target.is_dir())
    else:
        path.chmod(path.stat().st_mode | stat.S_IRGRP)
    before = path.lstat()
    with pytest.raises(ERRORS):
        ProfileLayout(root).for_run(SCOPE)
    assert path.lstat().st_ino == before.st_ino and path.lstat().st_mode == before.st_mode


def test_creating_run_does_not_open_other_profile(root, monkeypatch):
    foreign = ProfileLayout(root).for_run(replace(SCOPE, profile="themattcode"))
    own = ProfileLayout(root).for_run(SCOPE)
    # Derive the first distinct directory instead of assuming path naming.
    common = set(own.records.parents)
    branch = next(path for path in foreign.records.parents if path.parent in common)
    original_open = os.open

    def guarded_open(path, *args, **kwargs):
        assert branch.name not in os.fsdecode(path).split(os.sep)
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(os, "open", guarded_open)
    created = ProfileLayout(root).for_run(replace(SCOPE, repo_id=303))
    assert created.records.is_dir()


def test_parallel_runs_close_and_release_independently(root):
    scopes = (SCOPE, replace(SCOPE, run="cd" * 16))
    first, second = [ProfileLayout(root).for_run(scope) for scope in scopes]
    journals = []

    def open_journal(paths):
        journal = Journal(paths.journal, profile=SCOPE.profile)
        assert journal.check() == []
        journals.append(journal)
        return journal

    a = BrokerLifecycle(first.lock, lambda: open_journal(first))
    b = BrokerLifecycle(second.lock, lambda: open_journal(second))
    events = [dict(run_ref=scope.run, type="allocation", result="success", reason="ok",
                   timestamp="2026-12-17T14:00:00Z") for scope in scopes]
    last = dict(events[0], type="gate")
    with a.client():
        with b.client():
            journals[0].append(events[0])
            journals[1].append(events[1])
        with pytest.raises(JournalError):
            journals[1].check()
        with BrokerLifecycle(second.lock, Mock()).client():
            with pytest.raises(BlockingIOError):
                with BrokerLifecycle(first.lock, Mock()).client():
                    pytest.fail("active run lock was released")
            journals[0].append(last)
    for paths, expected in ((first, [events[0], last]), (second, [events[1]])):
        def reopen():
            journals.append(Journal(paths.journal, profile=SCOPE.profile))
            return journals[-1]

        with BrokerLifecycle(paths.lock, reopen).client():
            assert journals[-1].check() == expected
