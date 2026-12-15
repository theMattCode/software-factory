"""Baut den Prompt für einen Reviewer.

Bewusst NICHT enthalten: PR-Beschreibung, Commit-Nachrichten, Verlauf des Autors.
Der Reviewer sieht nur Änderung, Plan, Standards und Scanner-Bericht.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from common import FACTORY, ROOT, WORK, changed_files, git, read_frontmatter

MAX_INLINE_DIFF = 60_000


def role_for(reviewer: str) -> tuple[dict, str]:
    meta, body = read_frontmatter((FACTORY / "roles" / f"reviewer-{reviewer}.md").read_text(encoding="utf-8"))
    return meta, body.strip()


def build(reviewer: str, stage: str, base: str, head: str, checks_report: Path | None, depth: str) -> str:
    meta, body = role_for(reviewer)
    standard = (FACTORY / "standards" / meta["standard"]).read_text(encoding="utf-8")
    contract = (FACTORY / "roles" / "_ausgabevertrag.md").read_text(encoding="utf-8")
    files = changed_files(base, head)
    diff = git("diff", f"{base}...{head}")

    WORK.mkdir(parents=True, exist_ok=True)
    diff_path = WORK / "diff.patch"
    diff_path.write_text(diff, encoding="utf-8")
    rel_diff = diff_path.relative_to(ROOT)

    inline = diff if len(diff) <= MAX_INLINE_DIFF else diff[:MAX_INLINE_DIFF] + \
        f"\n\n[... gekürzt. Vollständiger Diff: {rel_diff} ...]\n"

    if stage == "plan":
        task = ("Stufe **plan**: Prüfe die Planungsartefakte in `docs/plan/` und `docs/adr/`, bevor Code entsteht. "
                "Fehler im Plan sind hier am billigsten zu beheben.")
    else:
        task = ("Stufe **code**: Prüfe die Code-Änderung gegen den freigegebenen Plan in `docs/plan/` "
                "und die ADRs in `docs/adr/`.")

    depth_hint = {
        "full": "Prüftiefe **vollständig**: risikoreiche Änderung, alle Regeln gründlich prüfen.",
        "light": "Prüftiefe **leicht**: risikoarme Änderung, auf offensichtliche Probleme konzentrieren.",
    }.get(depth, "Prüftiefe **standard**.")

    checks = ""
    if checks_report and checks_report.exists():
        checks = "\n## Bericht der deterministischen Checks\n\n" + checks_report.read_text(encoding="utf-8")[:20_000]

    return f"""# Auftrag: Review `{reviewer}`

{body}

{task}
{depth_hint}

Nutze nur lesende Werkzeuge. Lies bei Bedarf weitere Dateien im Repository.

## Geänderte Dateien
{chr(10).join('- ' + f for f in files) or '- (keine)'}

## Änderung (Diff)
```diff
{inline}
```
{checks}

## Dein Standard
{standard}

{contract}
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviewer", required=True, choices=["architecture", "security", "quality"])
    ap.add_argument("--stage", required=True, choices=["plan", "code"])
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--depth", default="standard")
    ap.add_argument("--checks-report", default=str(WORK / "checks.md"))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    prompt = build(args.reviewer, args.stage, args.base, args.head, Path(args.checks_report), args.depth)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(prompt, encoding="utf-8")
    print(f"Prompt für {args.reviewer} geschrieben: {args.out} ({len(prompt)} Zeichen)")


if __name__ == "__main__":
    main()
