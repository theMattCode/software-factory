"""Build a reviewer prompt without PR descriptions, commit messages or author history."""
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
        f"\n\n[... truncated. Full diff at {rel_diff} ...]\n"

    if stage == "plan":
        task = "Review the plan in `docs/plan/` and decisions in `docs/adr/` before implementation."
    else:
        task = "Review the code against the approved plan in `docs/plan/` and decisions in `docs/adr/`."

    depth_hint = {
        "full": "High risk. Check every rule in detail.",
        "light": "Low risk. Focus on clear defects.",
    }.get(depth, "Use standard review depth.")

    checks = ""
    if checks_report and checks_report.exists():
        checks = "\n## Automated check results\n\n" + checks_report.read_text(encoding="utf-8")[:20_000]

    return f"""# Review `{reviewer}`

{body}

{task}
{depth_hint}

Use read-only tools. Read additional repository files as needed. Write the report in English.

## Changed files
{chr(10).join('- ' + f for f in files) or '- (none)'}

## Diff
```diff
{inline}
```
{checks}

## Review criteria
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
    print(f"Prompt for {args.reviewer} written to {args.out} ({len(prompt)} characters)")


if __name__ == "__main__":
    main()
