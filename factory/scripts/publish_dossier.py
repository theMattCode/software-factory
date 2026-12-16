"""Veröffentlicht genau ein Dossier aus einem abgeschlossenen Factory-Lauf."""
from __future__ import annotations

import io
import json
import os
import re
import stat
import subprocess
import sys
import zipfile
from copy import copy
from datetime import datetime
from itertools import count
from pathlib import Path

MARKER = "<!-- factory-dossier -->"
MAX_ARCHIVE = 1024 * 1024
MAX_TEXT = 256 * 1024
MAX_CHARS = 65_536


class PublishError(Exception):
    """Nur konstante, für das Job-Log geeignete Meldungen."""


def positive(value: int) -> int:
    if type(value) is not int or value < 1:
        raise PublishError("Ungültige ID, Größe oder Laufnummer.")
    return value


def api(path: str, *, pages: bool = False, method: str = "GET", body: str | None = None,
        expected: type = dict):
    args = ["gh", "api", "--method", method, path]
    if pages:
        args += ["--paginate", "--slurp"]
    payload = None
    if body is not None:
        args += ["--input", "-"]
        payload = json.dumps({"body": body}).encode()
    try:
        # Auch Python-basierte CLI-Wrapper dürfen keine lokalen Module laden.
        result = subprocess.run(args, input=payload, env={**os.environ, "PYTHONSAFEPATH": "1"},
                                stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        raise PublishError("GitHub-API-Aufruf fehlgeschlagen.") from None
    if path.endswith("/zip"):
        return result.stdout
    data = json.loads(result.stdout.decode("utf-8"))
    if pages:
        if not isinstance(data, list) or not data:
            raise PublishError("GitHub lieferte keine gültigen Seiten.")
    elif not isinstance(data, expected):
        raise PublishError("Ungültige GitHub-Antwort.")
    return data


def context(repo: str) -> tuple[dict, int]:
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    run = event["workflow_run"]
    if not (re.fullmatch(r"[a-zA-Z0-9-]+/(?!\.{1,2}$)[a-zA-Z0-9_.-]+", repo)
            and event["repository"]["full_name"] == repo and event["action"] == "completed"
            and run["status"] == "completed" and run["conclusion"] in ("success", "failure")
            and run["name"] == "factory" and run["path"] == ".github/workflows/factory.yml"
            and run["event"] == "pull_request" and run["head_repository"]["full_name"] == repo
            and re.fullmatch("[0-9a-f]{40}", run["head_sha"])
            and isinstance(run["pull_requests"], list) and len(run["pull_requests"]) == 1):
        raise PublishError("Kein abgeschlossener Factory-Lauf für genau einen internen PR.")
    return run, positive(run["pull_requests"][0]["number"])


def timestamp(value: str) -> datetime:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise PublishError("Ungültiger UTC-Zeitpunkt.")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def download(base: str, run: dict) -> bytes:
    pages = api(f"{base}/actions/runs/{positive(run['id'])}/artifacts", pages=True)
    name = f"dossier-comment-{run['run_attempt']}"
    artifacts = []
    for page in pages:
        if not isinstance(page["artifacts"], list):
            raise PublishError("Ungültige Artefaktliste.")
        artifacts.extend(page["artifacts"])
    if len(artifacts) != pages[0]["total_count"]:
        raise PublishError("Unvollständige Artefaktliste.")
    matches = [item for item in artifacts if item["name"] == name]
    if len(matches) != 1 or matches[0]["expired"] is not False:
        raise PublishError("Kommentarartefakt fehlt, ist mehrdeutig oder abgelaufen.")
    item = matches[0]
    if not (timestamp(run["run_started_at"]) <= timestamp(item["created_at"])
            <= timestamp(run["updated_at"])):
        raise PublishError("Kommentarartefakt liegt außerhalb des Laufversuchs.")
    if positive(item["size_in_bytes"]) > MAX_ARCHIVE:
        raise PublishError("Kommentararchiv ist zu groß.")
    return api(f"{base}/actions/artifacts/{positive(item['id'])}/zip")


def read_comment(data: bytes) -> str:
    if len(data) > MAX_ARCHIVE:
        raise PublishError("Kommentararchiv ist zu groß.")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entry, = archive.infolist()
        # GitHub-ZIPs können ohne Unix-Dateityp geliefert werden.
        if (entry.orig_filename != "dossier-kommentar.md" or entry.external_attr & 0x10
                or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG)
                or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or entry.file_size > MAX_TEXT or entry.flag_bits & 1):
            raise PublishError("Unerlaubter ZIP-Eintrag.")
        if entry.compress_type == zipfile.ZIP_STORED and entry.compress_size != entry.file_size:
            raise PublishError("Widersprüchliche Größen im unkomprimierten ZIP-Eintrag.")
        # ZipExtFile schneidet vor der CRC-Prüfung bei file_size ab. Ein Byte
        # Überlauf zulassen, damit ein gültiges Präfix keine Überlänge verdeckt.
        bounded = copy(entry)
        bounded.file_size = MAX_TEXT + 1
        with archive.open(bounded) as stream:
            raw = stream.read(MAX_TEXT + 1)
        if len(raw) != entry.file_size:
            raise PublishError("Ungültige Dateigröße im ZIP.")
    text = raw.decode("utf-8")
    first, _, rest = text.partition("\n")
    if len(text) > MAX_CHARS or first.removesuffix("\r") != MARKER:
        raise PublishError("Dossiermarker fehlt oder Kommentar ist zu lang.")
    return rest


def render(run: dict, text: str) -> str:
    header = (f"{MARKER}\n<!-- factory-run: {run['run_number']}:{run['run_attempt']} -->\n\n"
              f"GitHub-Run {run['id']} · Head-SHA `{run['head_sha']}`\n\n"
              "**Text aus dem PR. Dieses Dossier ist keine Freigabe.**\n\n```\n")
    footer = "\n```"
    content = text.replace("`", "ˋ").replace("@", "＠")
    return header + content[:MAX_CHARS - len(header) - len(footer)] + footer


def existing(path: str) -> tuple[int | None, tuple[int, int]]:
    matches = 0
    comment_id = None
    version = ""
    for number in count(1):
        page = api(f"{path}?per_page=100&page={number}", expected=list)
        if not page:
            break
        for comment in page:
            lines = comment["body"].split("\n", 2)
            if comment["user"]["login"] == "github-actions[bot]" and lines[0].removesuffix("\r") == MARKER:
                matches += 1
                comment_id = positive(comment["id"])
                version = lines[1].removesuffix("\r") if len(lines) > 1 else ""
    if matches > 1:
        raise PublishError("Mehrere passende Dossier-Kommentare im PR.")
    if not version.startswith("<!-- factory-run"):
        return comment_id, (0, 0)
    match = re.fullmatch(r"<!-- factory-run: ([1-9][0-9]*):([1-9][0-9]*) -->", version)
    if not match:
        raise PublishError("Beschädigte Versionszeile im Dossier-Kommentar.")
    return comment_id, (int(match[1]), int(match[2]))


def publish() -> None:
    repo = os.environ["GITHUB_REPOSITORY"]
    run, number = context(repo)
    version = positive(run["run_number"]), positive(run["run_attempt"])
    base = f"repos/{repo}"
    body = render(run, read_comment(download(base, run)))
    path = f"{base}/issues/{number}/comments"
    comment_id, previous = existing(path)
    pr = api(f"{base}/pulls/{number}")
    if (positive(pr["number"]) != number or pr["state"] != "open"
            or pr["head"]["repo"]["full_name"] != repo or pr["head"]["sha"] != run["head_sha"]):
        raise PublishError("PR geschlossen, extern oder Head nicht mehr aktuell.")
    if previous > version:
        print("Übersprungen, eine neuere Version ist bereits veröffentlicht.")
        return

    method = "POST"
    if comment_id is not None:
        method, path = "PATCH", f"{base}/issues/comments/{comment_id}"
    written = positive(api(path, method=method, body=body)["id"])
    if comment_id is not None and written != comment_id:
        raise PublishError("GitHub bestätigte eine abweichende Kommentar-ID.")
    print(f"{method} PR #{number} · Kommentar-ID {written}")


if __name__ == "__main__":
    try:
        publish()
    except PublishError as error:
        sys.exit(str(error))
    except Exception:
        # Auch Parser- und ZIP-Fehler können fremden Text enthalten.
        sys.exit("Veröffentlichung fehlgeschlagen. Ereignis, API-Antwort oder ZIP ungültig.")
