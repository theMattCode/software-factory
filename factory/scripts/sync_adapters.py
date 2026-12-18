"""Generate repository instructions and role adapters from factory/."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from common import FACTORY, ROOT, read_frontmatter

NOTE = "<!-- Generated from factory/ by factory/scripts/sync_adapters.py. Run make sync to update. -->"

CLAUDE_SECTION = """
## Claude

- The six roles in `.claude/agents/` are planner, test-designer, implementer,
  reviewer-architecture, reviewer-security and reviewer-quality.
- Use the assigned independent reviewer for each review. Keep the implementation
  conversation out of the review context. Separate test design and implementation.
- Use the planner for planning. The user decides questions in `docs/plan/offene-fragen.yaml`.
"""

CODEX_SECTION = """
## Codex

- The six skills in `.agents/skills/` are planner, test-designer, implementer,
  reviewer-architecture, reviewer-security and reviewer-quality.
- Reviews run in separate read-only `codex exec` sessions through `make review`
  or CI. Never review in the implementation session.
- Keep test design and implementation in separate sessions. Use the planner
  for planning. The user decides questions in `docs/plan/offene-fragen.yaml`.
"""

def roles() -> list[tuple[dict, str]]:
    out = []
    for f in sorted((FACTORY / "roles").glob("*.md")):
        if f.name.startswith("_"):
            continue
        meta, body = read_frontmatter(f.read_text(encoding="utf-8"))
        out.append((meta, body.strip()))
    return out


def role_body(meta: dict, body: str) -> str:
    parts = ["Use the user’s preferred language in private chat. Write all artifacts, handoffs and public content in English.", "", body, "", f"Read `factory/standards/{meta['standard']}` before starting."]
    if meta.get("kind") == "reviewer":
        parts += ["", (FACTORY / "roles" / "_ausgabevertrag.md").read_text(encoding="utf-8").strip()]
    return "\n".join(parts) + "\n"


def render() -> dict[Path, str]:
    files: dict[Path, str] = {}
    rules = (FACTORY / "projektregeln.md").read_text(encoding="utf-8").strip()
    files[ROOT / "CLAUDE.md"] = f"{NOTE}\n\n{rules}\n{CLAUDE_SECTION}"
    files[ROOT / "AGENTS.md"] = f"{NOTE}\n\n{rules}\n{CODEX_SECTION}"
    for meta, body in roles():
        name, desc = meta["name"], meta["description"]
        fm = [f"name: {name}", f"description: {desc}"]
        if meta.get("tools"):
            fm.append("tools: " + ", ".join(meta["tools"]))
        files[ROOT / ".claude" / "agents" / f"{name}.md"] = \
            "---\n" + "\n".join(fm) + "\n---\n" + NOTE + "\n\n" + role_body(meta, body)
        files[ROOT / ".agents" / "skills" / name / "SKILL.md"] = \
            f"---\nname: {name}\ndescription: {desc}\n---\n{NOTE}\n\n" + role_body(meta, body)
    return files


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    files = render()
    stale = [p for p, c in files.items() if not p.exists() or p.read_text(encoding="utf-8") != c]
    if args.check:
        for p in stale:
            print(f"Stale or missing: {p.relative_to(ROOT)}")
        if stale:
            print("Run `make sync` and commit the updated files.")
        else:
            print("Adapters are up to date.")
        sys.exit(1 if stale else 0)
    for p, c in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(c, encoding="utf-8")
    print(f"{len(files)} adapter files generated ({len(stale)} changed).")


if __name__ == "__main__":
    main()
