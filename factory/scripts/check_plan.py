"""Check plan structure, coverage and unresolved questions."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

from common import ROOT, active_profile, load_config, read_frontmatter

LEVEL_FILES = {
    "scope": "1-ziel-scope.md",
    "architektur": "2-architektur.md",
    "features": "3-features.md",
    "tests": "4-tests.md",
    "tasks": "5-tasks.md",
}
AK_RE = re.compile(r"\bAK-\d+\b")


def check(plan_dir: Path, stage: str, require_ready: bool, max_rounds: int) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    if not plan_dir.exists():
        msg = f"Plan directory `{plan_dir.relative_to(ROOT) if plan_dir.is_relative_to(ROOT) else plan_dir}` missing"
        (errors if require_ready and stage == "code" else warnings).append(msg)
        return errors, warnings

    status, texts = {}, {}
    for level, fname in LEVEL_FILES.items():
        p = plan_dir / fname
        if not p.exists():
            errors.append(f"{fname}: Missing file")
            continue
        meta, body = read_frontmatter(p.read_text(encoding="utf-8"))
        texts[level] = body
        st = meta.get("status", "entwurf")
        status[level] = st
        if st not in ("entwurf", "ready"):
            errors.append(f"{fname}: unknown status '{st}' (allowed: entwurf, ready)")
        if "```mermaid" not in body:
            errors.append(f"{fname}: Missing required Mermaid diagram")
        if stage == "code" and st != "ready":
            (errors if require_ready else warnings).append(f"{fname}: status is '{st}', implementation requires 'ready'")

    # Every level 3 criterion must appear in level 4.
    if "features" in texts and "tests" in texts:
        aks = sorted(set(AK_RE.findall(texts["features"])), key=lambda x: int(x.split("-")[1]))
        missing = [ak for ak in aks if ak not in texts["tests"]]
        if not aks:
            (errors if status.get("features") == "ready" else warnings).append(
                "3-features.md: no acceptance criteria with ID AK-<n> found")
        if missing:
            target = errors if status.get("tests") == "ready" or stage == "code" else warnings
            target.append(f"4-tests.md: criteria without test cases: {', '.join(missing)}")

    # Refinement
    qfile = plan_dir / "offene-fragen.yaml"
    if qfile.exists():
        data = yaml.safe_load(qfile.read_text(encoding="utf-8")) or {}
        for q in data.get("fragen") or []:
            if q.get("status", "offen") != "offen":
                if q.get("status") == "entschieden" and not str(q.get("entscheidung", "")).strip():
                    errors.append(f"Question {q.get('id')}: marked as decided without a decision")
                continue
            level = q.get("ebene", "")
            if q.get("kritisch"):
                if status.get(level) == "ready":
                    errors.append(f"Question {q.get('id')}: critical and unresolved while level '{level}' is ready")
                elif stage == "code":
                    errors.append(f"Question {q.get('id')}: unresolved critical question blocks implementation")
            if int(q.get("runde", 1)) > max_rounds:
                errors.append(f"Question {q.get('id')}: {q.get('runde')} unresolved rounds. Escalate by "
                              "deferring or reducing scope")
    return errors, warnings


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["plan", "code"], default="plan")
    ap.add_argument("--profile")
    ap.add_argument("--plan-dir")
    args = ap.parse_args()

    cfg = load_config()
    prof = active_profile(cfg, args.profile)
    plan_dir = Path(args.plan_dir) if args.plan_dir else ROOT / cfg["refinement"]["plan_dir"]
    errors, warnings = check(plan_dir, args.stage, prof.get("require_ready_plan", True),
                             cfg["refinement"]["max_rounds"])

    print(f"### Plan check (stage {args.stage})")
    for e in errors:
        print(f"- ❌ {e}")
    for w in warnings:
        print(f"- ⚠️ {w}")
    if not errors and not warnings:
        print("- ✅ All plan checks passed")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
