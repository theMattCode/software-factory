"""Lokaler Zielvorschlag aus vorab durch den Host verifizierten Checkouts."""

import os
import re
import stat
import subprocess
from contextlib import ExitStack
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Target:
    host: str
    repo_id: int
    owner: str
    name: str
    default_branch: str
    owner_type: str
    owner_id: int


@dataclass(frozen=True, slots=True)
class Proposal:
    checkout: Path
    target: Target
    confirmed: bool = field(default=False, init=False)


_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
_DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def valid_host(host: str) -> bool:
    return (type(host) is str and len(host) <= 253
            and all(_LABEL.fullmatch(part) for part in host.split(".")))


def valid_owner(owner: str) -> bool:
    return type(owner) is str and _LABEL.fullmatch(owner) is not None


def valid_target(target: Target) -> bool:
    if (type(target) is not Target or not valid_host(target.host)
            or type(target.repo_id) is not int or target.repo_id <= 0
            or type(target.owner_id) is not int or target.owner_id <= 0
            or type(target.owner_type) is not str or target.owner_type not in ("Organization", "User")
            or not valid_owner(target.owner) or type(target.name) is not str
            or target.name in (".", "..") or not re.fullmatch(r"[a-zA-Z0-9_.-]+", target.name)):
        return False
    branch = target.default_branch
    return (type(branch) is str and branch not in ("@", "HEAD") and branch.isprintable()
            and not branch.startswith("-") and not branch.endswith(".")
            and not any(c in branch for c in " ~^:?*[\\") and ".." not in branch and "@{" not in branch
            and all(part and not part.startswith(".") and not part.endswith(".lock")
                    for part in branch.split("/")))


def _directory(stack: ExitStack, parent: int | None, name: str) -> int:
    fd = os.open(name, _DIRECTORY, dir_fd=parent)
    stack.callback(os.close, fd)
    return fd


def _exists(directory: int, name: str) -> bool:
    try:
        os.stat(name, dir_fd=directory, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def _check_path(stack: ExitStack, checkout: int, relative: Path, *, cwd: bool) -> None:
    parent = checkout
    for i, part in enumerate(relative.parts):
        if part.casefold() == ".git":
            raise ValueError
        mode = os.stat(part, dir_fd=parent, follow_symlinks=False).st_mode
        if stat.S_ISREG(mode) and i == len(relative.parts) - 1 and not cwd:
            return
        parent = _directory(stack, parent, part)
        if _exists(parent, ".git"):
            raise ValueError


def _config(stack: ExitStack, checkout: int) -> bytes:
    git = _directory(stack, checkout, ".git")
    if any(_exists(git, name) for name in ("commondir", "config.worktree", "gitdir")):
        raise ValueError
    for name in ("objects", "refs"):
        _directory(stack, git, name)
    if not stat.S_ISREG(os.stat("HEAD", dir_fd=git, follow_symlinks=False).st_mode):
        raise ValueError
    fd = os.open("config", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=git)
    stack.callback(os.close, fd)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError
    with os.fdopen(fd, "rb", closefd=False) as config:
        raw = config.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024 or b"\0" in raw:
        raise ValueError
    return raw


def _matches(raw: bytes, target: Target) -> bool:
    # Git erhält nur den bereits gelesenen Inhalt und keinen Projektpfad.
    result = subprocess.run(
        ["/usr/bin/git", "config", "--no-includes", "--file", "-", "--list", "-z"],
        input=raw, cwd="/", env={"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"},
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True,
    )
    urls = []
    for item in result.stdout.decode("utf-8").split("\0"):
        key, _, value = item.partition("\n")
        if key == "remote.origin.url":
            urls.append(value)
        elif key.startswith(("include.", "includeif.", "url.")):
            return False
        elif key.startswith("branch.") and key.endswith((".remote", ".pushremote")):
            if value != "origin":
                return False
        elif (key in ("core.worktree", "extensions.worktreeconfig")
              or (key == "remote.pushdefault" and value != "origin")
              or (key == "core.bare" and value.lower() != "false")
              or (key.startswith("remote.") and key.endswith((".url", ".pushurl", ".vcs")))):
            return False
    repo = f"{target.owner}/{target.name}"
    return len(urls) == 1 and urls[0] in {
        prefix + repo + suffix
        for prefix in (f"https://{target.host}/", f"git@{target.host}:", f"ssh://git@{target.host}/")
        for suffix in ("", ".git")
    }


def suggest_target(root: Path, targets: dict[Path, Target], *, paths=(), cwd=None,
                   repo_name: str | None = None) -> Proposal | None:
    """Nur übereinstimmende Hinweise verwenden. Ein Vorschlag erteilt keine Freigabe."""
    if (type(root) is not type(Path()) or root.anchor != "/" or type(targets) is not dict
            or (type(paths) is not tuple and type(paths) is not list)
            or (repo_name is not None and type(repo_name) is not str)):
        return None
    if any(type(p) is not type(root) or not valid_target(t) for p, t in targets.items()):
        return None
    try:
        hints = []
        values = (*paths, cwd) if cwd is not None else paths
        for i, value in enumerate(values):
            if (type(value) is not str and type(value) is not type(root)) or not value:
                return None
            hint = root / value
            hint.relative_to(root)
            if ".." in hint.parts:
                return None
            if i == len(paths) and hint == root and root not in targets:
                continue  # Die gemeinsame Workspace-Wurzel bezeichnet kein Projekt.
            hints.append(hint)
        if not hints and repo_name is None:
            return None
        candidates = [(p, t) for p, t in targets.items()
                      if (repo_name is None or t.name == repo_name)
                      and all(hint.is_relative_to(p) for hint in hints)]
        (checkout, target), = candidates
        checkout.relative_to(root)
        if ".." in checkout.parts:
            return None
        with ExitStack() as stack:
            fd = _directory(stack, None, "/")
            for part in checkout.parts[1:]:
                fd = _directory(stack, fd, part)
            for i, hint in enumerate(hints):
                _check_path(stack, fd, hint.relative_to(checkout), cwd=i == len(paths))
            if _matches(_config(stack, fd), target):
                return Proposal(checkout, target)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return None
