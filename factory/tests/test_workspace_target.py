"""T-01 / ADR-0011: local proposals from independently verified checkout targets."""
import subprocess

import pytest

from workspace_target import Target, suggest_target


FRONT = Target("github.com", 101, "acme", "frontend", "stable", owner_type="Organization", owner_id=501)
BACK = Target("github.com", 202, "acme", "backend", "main", owner_type="Organization", owner_id=501)


def checkout(path, url):
    subprocess.run(["git", "init", "--quiet", "--template=", "-b", "local", str(path)],
                   check=True)
    (path / "src").mkdir()
    (path / "src/calendar.ts").write_text("local edit", encoding="utf-8")
    config = path / ".git/config"
    with config.open("a", encoding="utf-8") as stream:
        stream.write(f'[remote "origin"]\n    url = {url}\n')
    return path


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_CONFIG_COUNT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    # Folder names deliberately suggest the wrong repository.
    front = checkout(root / "backend", "git@github.com:acme/frontend.git")
    back = checkout(root / "frontend", "https://github.com/acme/backend.git")
    return root, {front: FRONT, back: BACK}


@pytest.mark.parametrize("hint", ["relative", "absolute", "name", "cwd", "combined"])
def test_only_proposes_actual_checkout_and_verified_default_branch(workspace, hint):
    root, targets = workspace
    front = root / "backend"
    hints = {
        "relative": dict(paths=["backend/src/calendar.ts"]),
        "absolute": dict(paths=[front / "src/calendar.ts"]),
        "name": dict(repo_name="frontend"),
        "cwd": dict(cwd=front / "src"),
        "combined": dict(repo_name="frontend", cwd=front, paths=["backend/src/calendar.ts"]),
    }
    for candidates in (targets, dict(reversed(targets.items()))):
        proposal = suggest_target(root, candidates, **hints[hint])
        assert proposal.checkout == front
        assert proposal.target == FRONT
        assert proposal.confirmed is False


@pytest.mark.parametrize("hints", [
    {}, {"repo_name": "unknown"}, {"paths": ["backend/missing"]},
    {"paths": ["backend/src/calendar.ts", "frontend/src/calendar.ts"]},
    {"paths": ["backend/src/calendar.ts"], "repo_name": "backend"},
    {"paths": ["backend/src/calendar.ts", "unmapped.txt"]},
    {"paths": ["../outside"]},
])
def test_unresolved_or_conflicting_hints_do_not_select(workspace, hints):
    root, targets = workspace
    assert suggest_target(root, targets, **hints) is None


def test_common_workspace_root_is_neutral_but_not_a_target(workspace):
    root, targets = workspace
    assert suggest_target(root, targets, cwd=root) is None
    proposal = suggest_target(root, targets, cwd=root, paths=["backend/src/calendar.ts"])
    assert proposal.checkout == root / "backend"
    assert proposal.target == FRONT and proposal.confirmed is False
    assert suggest_target(root, targets, cwd=root, repo_name="backend").target == BACK


def test_cwd_conflict_and_ambiguous_names_across_owners(workspace):
    root, targets = workspace
    assert suggest_target(root, targets, repo_name="frontend", cwd=root / "frontend") is None
    assert suggest_target(root, targets, paths=["backend/src/calendar.ts"],
                          cwd=root / "frontend") is None
    other = checkout(root / "third", "https://github.com/other/frontend")
    targets[other] = Target("github.com", 303, "other", "frontend", "release", owner_type="Organization", owner_id=502)
    assert suggest_target(root, targets, repo_name="frontend") is None


def test_ssh_https_and_renamed_checkout_keep_identity(workspace):
    root, targets = workspace
    for target, path in [(BACK, root / "frontend"), (FRONT, root / "backend")]:
        assert suggest_target(root, targets, cwd=path).target == target
    moved = (root / "backend").rename(root / "renamed")
    config = moved / ".git/config"
    config.write_text(config.read_text().replace("git@github.com:", "https://github.com/"))
    assert suggest_target(root, {moved: FRONT}, cwd=moved).target == FRONT


@pytest.mark.parametrize("url", [
    "https://user:token@github.com/acme/frontend.git",
    "https://github.com.invalid/acme/frontend.git", "https://github.com@invalid/acme/frontend",
    "https://github.com/other/frontend", "git@github.com:acme/backend.git",
    "git@invalid:acme/frontend.git", "https://github.com/acme/frontend.git?redirect=invalid",
    "file:///tmp/frontend", "https://github.com/acme/frontend.git\n    url = https://invalid/x/y",
    "https://github.com/acme/frontend.git\n    pushurl = git@github.com:other/frontend.git",
])
def test_untrusted_or_ambiguous_remote_cannot_match(url, workspace):
    root, _ = workspace
    path = checkout(root / "another", url)
    assert suggest_target(root, {path: FRONT}, cwd=path) is None


@pytest.mark.parametrize("relative", ["src/calendar.ts", "src", ".git/config", ".git"])
def test_symlink_even_to_valid_data_cannot_supply_a_hint_or_config(workspace, relative):
    root, targets = workspace
    original = root / "backend" / relative
    destination = original.rename(root / "moved")
    original.symlink_to(destination)
    assert suggest_target(root, targets, paths=["backend/src/calendar.ts"]) is None


def test_unverified_common_git_directory_blocks_proposal(workspace):
    root, targets = workspace
    front = root / "backend"
    (front / ".git/commondir").write_text("../../frontend/.git\n")
    assert suggest_target(root, targets, cwd=front) is None


@pytest.mark.parametrize("remote, extra", [
    ("origin", ""),
    ("other", ""),
    ("origin", '[include]\n    path = ../extra.conf\n'),
    ("origin", '[url "https://invalid/"]\n    insteadOf = https://github.com/\n'),
])
def test_normal_tracking_branch_but_no_redirected_configuration(workspace, remote, extra):
    root, targets = workspace
    back = root / "frontend"
    (back / ".git/HEAD").write_text("ref: refs/heads/main\n")
    (back / "extra.conf").write_text('[remote "origin"]\n    url = https://invalid/acme/backend\n')
    with (back / ".git/config").open("a", encoding="utf-8") as config:
        config.write(f'[branch "main"]\n    remote = {remote}\n    merge = refs/heads/main\n')
        config.write(extra)
    result = suggest_target(root, targets, cwd=back)
    if remote == "origin" and not extra:
        assert result.target == BACK and result.confirmed is False
    else:
        assert result is None


def test_no_project_program_runs_or_checkout_changes(workspace):
    root, targets = workspace
    front = root / "backend"
    script = front / "probe"
    script.write_text('#!/bin/sh\ntouch "$PWD/EXECUTED"\n', encoding="utf-8")
    script.chmod(0o700)
    hooks = front / ".git/hooks"
    hooks.mkdir(exist_ok=True)
    (hooks / "post-checkout").symlink_to(script)
    with (front / ".git/config").open("a", encoding="utf-8") as config:
        config.write('[core]\n    fsmonitor = ./probe\n    sshCommand = ./probe\n')

    def snapshot():
        return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

    before = snapshot()
    proposal = suggest_target(root, targets, paths=["backend/src/calendar.ts"])
    assert proposal.target == FRONT and proposal.confirmed is False
    assert snapshot() == before
