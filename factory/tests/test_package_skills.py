import re
from pathlib import PurePosixPath
from zipfile import ZipFile

import yaml

from package_skills import build


def test_portable_skills(tmp_path):
    build(tmp_path)
    for app, profile in (("codex", "itdesign"), ("claude", "themattcode")):
        with ZipFile(tmp_path / f"{app}.zip") as z:
            assert len([n for n in z.namelist() if n.endswith("/SKILL.md")]) == 7
            entry = z.read("software-factory/SKILL.md").decode()
            assert profile in entry and "@APP@" not in entry and "@FOLLOWUP@" not in entry
            assert all(PurePosixPath(n).suffix in {".md", ".json"} for n in z.namelist())
            assert not any("scripts" in PurePosixPath(n).parts for n in z.namelist())


def test_skills_resolve_without_repository_or_runtime(tmp_path):
    build(tmp_path)
    for app, prefix in (("codex", "$"), ("claude", "/")):
        with ZipFile(tmp_path / f"{app}.zip") as z:
            names = set(z.namelist())
            for path in names:
                assert not PurePosixPath(path).is_absolute() and ".." not in PurePosixPath(path).parts
                text = z.read(path).decode()
                assert not re.search(r"@[A-Z]+@", text)
                if not path.endswith("/SKILL.md"):
                    continue
                folder = path.split("/")[0]
                meta = yaml.safe_load(text.split("---", 2)[1])
                assert meta["name"] == folder and meta["description"]
                for ref in re.findall(r"(?:standards|references|schemas)/[a-z0-9.-]+", text):
                    assert f"{folder}/{ref.rstrip('.')}" in names
                if folder == "software-factory":
                    calls = set(re.findall(re.escape(prefix) + r"(factory-[a-z-]+)", text))
                    assert {f"{call}/SKILL.md" for call in calls} == {
                        n for n in names if n.startswith("factory-") and n.endswith("/SKILL.md")}


def test_english_artifact_policy_and_portable_names(tmp_path):
    import json
    build(tmp_path)
    for app in ("codex", "claude"):
        with ZipFile(tmp_path / f"{app}.zip") as archive:
            for path in archive.namelist():
                text = archive.read(path).decode()
                if path.endswith("/SKILL.md"):
                    assert "English" in text
                assert not re.search(r"[äöüßÄÖÜ]|\b(?:entwurf|architektur|kritisch|entscheidung)\b", path + text)
                if path.endswith("review-result.schema.json"):
                    fields = json.loads(text)["properties"]["findings"]["items"]["properties"]
                    assert "architecture" in fields["plan_level"]["enum"]
            standards = archive.read("factory-planner/standards/planning.md").decode()
            assert "open-questions.yaml" in standards and "2-architecture.md" in standards
