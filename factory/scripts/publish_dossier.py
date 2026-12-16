"""Veröffentlicht genau ein Dossier aus einem abgeschlossenen Factory-Lauf."""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import stat
import struct
import subprocess
import sys
import zipfile
import zlib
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
    try:
        data = json.loads(result.stdout.decode("utf-8"))
    except (ValueError, RecursionError):
        raise PublishError("Ungültiges JSON in der GitHub-API-Antwort.") from None
    if pages:
        if not isinstance(data, list) or not data:
            raise PublishError("GitHub lieferte keine gültigen Seiten.")
    elif not isinstance(data, expected):
        raise PublishError("Ungültige JSON-Struktur in der GitHub-API-Antwort.")
    return data


def context(repo: str) -> tuple[dict, int]:
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    run = event["workflow_run"]
    if not (re.fullmatch(r"[a-zA-Z0-9-]+/(?!\.{1,2}$)[a-zA-Z0-9_.-]+", repo)
            and event["repository"]["full_name"] == repo and event["action"] == "completed"
            and run["status"] == "completed" and run["conclusion"] in ("success", "failure")
            and run["name"] == "factory" and run["path"] == ".github/workflows/factory.yml"
            and run["event"] == "pull_request" and run["head_repository"]["full_name"] == repo
            and re.fullmatch("[0-9a-f]{40}|[0-9a-f]{64}", run["head_sha"])
            and isinstance(run["pull_requests"], list) and len(run["pull_requests"]) == 1):
        raise PublishError("Kein abgeschlossener Factory-Lauf für genau einen internen PR.")
    for key in ("id", "run_number", "run_attempt"):
        positive(run[key])
    if timestamp(run["run_started_at"]) > timestamp(run["updated_at"]):
        raise PublishError("Ungültiges Zeitfenster.")
    return run, positive(run["pull_requests"][0]["number"])


def timestamp(value: str) -> datetime:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise PublishError("Ungültiger UTC-Zeitpunkt.")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")


def download(base: str, run: dict) -> bytes:
    pages = api(f"{base}/actions/runs/{run['id']}/artifacts", pages=True)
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


# Lokaler Dateikopf nach ZIP APPNOTE 4.3.7, ohne Version und Zeitstempel.
LOCAL_HEADER = struct.Struct("<4s2xHH4xIIIHH")
DESCRIPTOR = 0x08


def zip_payload(data: bytes, entry: zipfile.ZipInfo, directory: int) -> bytes:
    signature, flags, method, crc, packed, size, name_len, extra_len = LOCAL_HEADER.unpack_from(
        data, entry.header_offset)
    name = entry.header_offset + LOCAL_HEADER.size
    start = name + name_len + extra_len
    end = start + entry.compress_size
    if (signature != b"PK\x03\x04" or flags != entry.flag_bits or method != entry.compress_type
            or data[name:name + name_len] != b"dossier-kommentar.md" or end > directory):
        raise PublishError("Ungültiger lokaler ZIP-Dateikopf.")

    expected = (entry.CRC, entry.compress_size, entry.file_size)
    # Bei genau einem Eintrag folgt direkt der optionale Deskriptor und
    # anschließend das Zentralverzeichnis. Auch die Signatur ist optional.
    descriptor = data[end:directory]
    if flags & DESCRIPTOR:
        values = struct.pack("<III", *expected)
        if (descriptor not in (values, b"PK\x07\x08" + values)
                or any(v not in (0, want) for v, want in zip((crc, packed, size), expected))):
            raise PublishError("Ungültiger ZIP-Datendeskriptor.")
    elif descriptor or (crc, packed, size) != expected:
        raise PublishError("Widersprüchliche ZIP-Metadaten.")

    # ZipExtFile schneidet bei der deklarierten Größe ab. Hier das tatsächliche
    # Ende des DEFLATE-Stroms prüfen, mit höchstens einem Byte Überlauf.
    raw = data[start:end]
    if method == zipfile.ZIP_DEFLATED:
        decoder = zlib.decompressobj(-zlib.MAX_WBITS)
        raw = decoder.decompress(raw, MAX_TEXT + 1)
        if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise PublishError("Ungültiger ZIP-Datenstrom.")
    if len(raw) != entry.file_size or zlib.crc32(raw) != entry.CRC:
        raise PublishError("Ungültige Größe oder Prüfsumme im ZIP.")
    return raw


def read_comment(data: bytes) -> str:
    if len(data) > MAX_ARCHIVE:
        raise PublishError("ZIP-Archiv ist zu groß.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entry, = archive.infolist()
            # Nur DEFLATE-Optionen, Datendeskriptor und UTF-8-Flag zulassen.
            if (entry.orig_filename != "dossier-kommentar.md" or entry.external_attr & 0x10
                    or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG)
                    or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or entry.file_size > MAX_TEXT or entry.flag_bits & ~0x80e
                    or not 0 <= entry.header_offset < archive.start_dir <= len(data)):
                raise PublishError("Unerlaubter ZIP-Eintrag.")
            raw = zip_payload(data, entry, archive.start_dir)
    except (zipfile.BadZipFile, ValueError, OSError, struct.error, zlib.error, NotImplementedError):
        raise PublishError("Ungültiges ZIP-Archiv.") from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise PublishError("Ungültiges UTF-8 im Kommentar.") from None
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


def scan(path: str) -> tuple[bytes, int | None, tuple[int, int]]:
    ids = hashlib.sha256()
    comment_id = None
    version = (0, 0)
    for number in count(1):
        page = api(f"{path}?per_page=100&page={number}", expected=list)
        if not page:
            break
        for comment in page:
            current_id = positive(comment["id"])
            ids.update(f"{current_id}\n".encode("ascii"))
            lines = comment["body"].split("\n", 2)
            if comment["user"]["login"] != "github-actions[bot]" or lines[0].removesuffix("\r") != MARKER:
                continue
            if comment_id is not None:
                raise PublishError("Mehrere passende Dossier-Kommentare im PR.")
            comment_id = current_id
            if len(lines) > 1:
                version = parse_version(lines[1].removesuffix("\r"))
    return ids.digest(), comment_id, version


def parse_version(version: str) -> tuple[int, int]:
    if not version.startswith("<!-- factory-run"):
        return (0, 0)
    match = re.fullmatch(r"<!-- factory-run: ([1-9][0-9]*):([1-9][0-9]*) -->", version)
    if not match:
        raise PublishError("Beschädigte Versionszeile im Dossier-Kommentar.")
    return int(match[1]), int(match[2])


def existing(path: str) -> tuple[int | None, tuple[int, int]]:
    first = scan(path)
    if first != scan(path):
        raise PublishError("Die Kommentarliste hat sich während der Suche geändert.")
    _, comment_id, version = first
    return comment_id, version


def publish() -> None:
    try:
        repo = os.environ["GITHUB_REPOSITORY"]
        run, number = context(repo)
    except (KeyError, TypeError, OSError, ValueError, RecursionError, PublishError):
        raise PublishError("Ungültiges oder unvollständiges GitHub-Ereignis.") from None
    version = run["run_number"], run["run_attempt"]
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
        sys.exit("Veröffentlichung fehlgeschlagen. Unerwartete API-Antwort.")
