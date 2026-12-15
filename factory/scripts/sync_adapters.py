"""Erzeugt die werkzeugspezifischen Dateien aus den Rollen und Regeln in factory/.

Claude:  CLAUDE.md, .claude/agents/<rolle>.md (Subagents)
Codex:   AGENTS.md, .agents/skills/<rolle>/SKILL.md (Skills)

--check: prüft nur, ob die generierten Dateien aktuell sind (für die CI).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from common import FACTORY, ROOT, read_frontmatter

NOTE = "<!-- Generiert von factory/scripts/sync_adapters.py aus factory/. Nicht von Hand ändern, sondern `make sync`. -->"

CLAUDE_SECTION = """
## Claude-spezifisch

- Die Rollen sind Subagents in `.claude/agents/`: `planner`, `test-designer`, `implementer`, `reviewer-architecture`, `reviewer-security`, `reviewer-quality`.
- Reviews laufen immer über den jeweiligen Reviewer-Subagent, nie im Hauptkontext. So sieht der Reviewer den Verlauf der Implementierung nicht.
- Test-Design und Implementierung nie in derselben Session.
- Planung: Subagent `planner`; offene Fragen beantwortest du (Mensch) in `docs/plan/offene-fragen.yaml`.
"""

CODEX_SECTION = """
## Codex-spezifisch

- Die Rollen sind Skills in `.agents/skills/`: `planner`, `test-designer`, `implementer`, `reviewer-architecture`, `reviewer-security`, `reviewer-quality`.
- Reviews laufen in eigenen `codex exec`-Läufen mit Sandbox `read-only` (lokal `make review`, in der CI automatisch), nie in der Session der Implementierung.
- Test-Design und Implementierung nie in derselben Session.
- Planung: Skill `planner`; offene Fragen beantwortet der Mensch in `docs/plan/offene-fragen.yaml`.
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
    parts = [body, "", f"Verbindlicher Standard: `factory/standards/{meta['standard']}`. Lies ihn vor Beginn."]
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
            print(f"Veraltet oder fehlend: {p.relative_to(ROOT)}")
        if stale:
            print("Bitte `make sync` ausführen und committen.")
        else:
            print("Adapter sind aktuell.")
        sys.exit(1 if stale else 0)
    for p, c in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(c, encoding="utf-8")
    print(f"{len(files)} Adapter-Dateien erzeugt ({len(stale)} geändert).")


if __name__ == "__main__":
    main()
