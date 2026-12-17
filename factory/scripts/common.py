"""Gemeinsame Hilfsfunktionen der Factory-Skripte."""
from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
FACTORY = ROOT / "factory"
WORK = ROOT / ".factory" / "work"
SEVERITIES = ["blocker", "major", "minor"]
PLAN_LEVELS = ["scope", "architektur", "features", "tests", "tasks", "code"]


def load_config(path: str | Path | None = None) -> dict:
    p = Path(path) if path else FACTORY / "profiles.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def active_profile(cfg: dict, override: str | None = None) -> dict:
    name = override or os.environ.get("FACTORY_PROFILE") or cfg.get("active_profile", "themattcode")
    if name not in cfg["profiles"]:
        raise SystemExit(f"Unbekanntes Profil: {name}")
    prof = dict(cfg["profiles"][name])
    prof["name"] = name
    prof.setdefault("block_on", ["blocker"])
    prof.setdefault("human_review", "off")
    prof.setdefault("dossier", "minimal")
    return prof


def match(path: str, pattern: str) -> bool:
    """Glob-Vergleich mit Unterstützung für **/ am Anfang."""
    path = path.replace("\\", "/")
    return fnmatch.fnmatch(path, pattern) or fnmatch.fnmatch(path, pattern.replace("**/", ""))


def match_any(path: str, patterns: list[str]) -> bool:
    return any(match(path, p) for p in patterns)


def git(*args: str, cwd: Path = ROOT, check: bool = True) -> str:
    res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} fehlgeschlagen: {res.stderr.strip()}")
    return res.stdout


def changed_files(base: str, head: str = "HEAD") -> list[str]:
    out = git("diff", "--name-only", f"{base}...{head}")
    return [line for line in out.splitlines() if line.strip()]


def read_frontmatter(text: str) -> tuple[dict, str]:
    """Trennt YAML-Frontmatter vom Inhalt."""
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    return (yaml.safe_load(m.group(1)) or {}), m.group(2)


def load_results(results_dir: str | Path) -> dict[str, dict]:
    results = {}
    d = Path(results_dir)
    if not d.exists():
        return results
    for f in sorted(d.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and "reviewer" in data:
            results[data["reviewer"]] = data
    return results


def load_acceptances(path: str | Path | None = None) -> list[dict]:
    p = Path(path) if path else ROOT / "docs" / "risikoakzeptanzen.yaml"
    if not p.exists():
        return []
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    valid = []
    for a in data.get("akzeptanzen") or []:
        if a.get("finding_id") and str(a.get("begruendung", "")).strip() and str(a.get("akzeptiert_von", "")).strip():
            valid.append(a)
    return valid


def write_github_output(path: str | None, values: dict) -> None:
    if not path:
        return
    with open(path, "a", encoding="utf-8") as fh:
        for k, v in values.items():
            fh.write(f"{k}={v}\n")
