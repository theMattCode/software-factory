"""Build English skill archives without installing them or modifying a target repository."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo

from common import FACTORY, ROOT
from sync_adapters import roles, role_body

PROFILES = {"codex": "itdesign", "claude": "themattcode"}
FOLLOWUP = {
    "codex": "For itdesign, present each proposal and rationale separately. Act only after "
             "explicit consent. Reassess and ask again if the basis changes. At the next "
             "check after 24 hours, flag outstanding approval for the current head. "
             "Comments do not reset the clock.",
    "claude": "For themattcode, handle justified changes within scope independently. "
              "Action-specific permissions and GitHub rules still apply.",
}

# The repository checker still uses legacy file names and wire values.
# Portable plans use English names throughout, including the review schema.
PORTABLE = {
    "factory/standards/": "standards/", "factory/schemas/": "schemas/",
    "planung.md": "planning.md", "diagramme.md": "diagrams.md",
    "1-ziel-scope.md": "1-scope.md", "architektur": "architecture",
    "offene-fragen.yaml": "open-questions.yaml", "entwurf": "draft",
    "kritisch": "critical", "entscheidung": "decision", "`runde`": "`round`",
    "AK-": "AC-", "`test-designer`": "`factory-test-designer`",
    "`reviewer-*`": "`factory-reviewer-*`",
}


def portable(text: str) -> str:
    for old, new in PORTABLE.items():
        text = text.replace(old, new)
    return text


def bundle(app: str) -> dict[str, str]:
    profile = PROFILES[app]
    prefix = "$" if app == "codex" else "/"
    replacements = {
        "@APP@": "Codex" if app == "codex" else "Claude Code",
        "@PROFILE@": profile, "@FOLLOWUP@": FOLLOWUP[app],
        "@PREFIX@": prefix, "@START@": prefix + "software-factory",
        "@OTHER@": "Claude Code" if app == "codex" else "Codex",
        "@RELEASE@": (
            "For itdesign, verify human approval separately from GitHub status. Compare two "
            "complete readings of the same base and head. Require a current, unrevoked "
            "APPROVED review for the head from a CODEOWNER of at least one changed path "
            "according to the base branch. Require a separate line starting with `Reviewed:` "
            "and at least ten meaningful characters in that review. Keep approval pending "
            "if an eligible reviewer requests changes or the evidence is incomplete."
            if app == "codex" else
            "The themattcode profile requires no additional Factory approval. "
            "Respect the target repository's rules."
        ),
    }
    files = {}
    for path in ("SKILL.md", "references/pr-maintenance.md"):
        content = (FACTORY / "skills/software-factory" / path).read_text(encoding="utf-8")
        for marker, value in replacements.items():
            content = content.replace(marker, value)
        files["software-factory/" + path] = content
    schema = "schemas/review-result.schema.json"
    for meta, body in roles():
        name = "factory-" + meta["name"]
        desc = meta["description"]
        text = portable(role_body(meta, body))
        if meta["kind"] == "reviewer":
            handoff = ("Review only the supplied revision in a fresh read-only session. "
                       "Return the report to the coordinating chat for that revision.")
        else:
            handoff = ("Return changed files, the revision and open issues to the "
                       "coordinating chat. Do not switch roles yourself.")
        files[name + "/SKILL.md"] = (
            f"---\nname: {name}\ndescription: {desc}\n---\n\n"
            f"Use this role only for Software Factory work in {app} ({profile}). "
            "Use the handoff from the coordinating chat. Ask for missing scope, "
            "run directory or revision. Resolve standards and schemas relative to "
            "this SKILL.md. Resolve docs/plan/ and docs/adr/ inside the external run "
            "directory. Do not publish or forward work independently. "
            + handoff + "\n\n" + text)
        for standard in {meta["standard"], "diagramme.md", "planung.md"}:
            path = "standards/" + standard
            files[name + "/" + portable(path)] = portable((FACTORY / path).read_text(encoding="utf-8"))
        if meta["kind"] == "reviewer":
            files[name + "/" + schema] = portable((FACTORY / schema).read_text(encoding="utf-8"))
    return files


def build(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    for app in PROFILES:
        target = directory / f"{app}.zip"
        files = bundle(app)
        with NamedTemporaryFile(dir=directory, delete=False) as temp:
            path = Path(temp.name)
        try:
            with ZipFile(path, "w") as archive:
                for name, text in sorted(files.items()):
                    archive.writestr(ZipInfo(name), text.encode("utf-8"))
            path.replace(target)
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    build(ROOT / ".factory" / "skills")
