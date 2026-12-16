"""T1 acceptance tests. The publisher sees only a local gh executable."""
import io
import json
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import weakref
import zipfile
import zlib

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "factory/scripts"
WORKFLOWS = ROOT / ".github/workflows"
MARKER = "<!-- factory-dossier -->"
FILE = "dossier-kommentar.md"
BODY = MARKER + '\nDossierProbe "Zitat" $(echo Probe)\nPR 777 fremd/repo\n'
TOKEN = "TokenProbe"
BOT = "github-actions[bot]"
REPO = "demo/projekt"
SHA = "a" * 40
API = "repos/" + REPO
LIST = API + "/issues/42/comments"
PATCH = API + "/issues/comments/17"
PR = API + "/pulls/42"
ARTIFACTS = API + "/actions/runs/99/artifacts"
DOWNLOAD = API + "/actions/artifacts/123/zip"
MIB = 1024 * 1024
START = "2026-01-03T08:30:00Z"
END = "2026-01-03T08:40:00Z"


@pytest.mark.parametrize("large", [False, True])
def test_t1_01_dossier(tmp_path, large):
    results = tmp_path / "results"
    results.mkdir()
    for reviewer in ("quality", "architecture", "security"):
        report = dict(reviewer=reviewer, stage="code", verdict="pass",
                      checked_scope=["Geprüfte Regeln"], findings=[])
        if reviewer == "security":
            report["findings"] = [
                dict(id=f"{reviewer}-{i}", severity="minor", rule="Q1",
                     title="Prüfung " + "x" * 150, evidence="Beleg", plan_level="code")
                for i in range(500 if large else 1)
            ]
        (results / f"{reviewer}.json").write_text(json.dumps(report))
    risk = dict(profile="firma", engine="codex", stage="code", tags=[], depth="full",
                human_review=True, human_review_reasons=[], changed_files=[])
    (tmp_path / "risk.json").write_text(json.dumps(risk))
    excerpt = "RohberichtProbe".ljust(14990, "x") + "AuszugEnde"
    (tmp_path / "checks.md").write_text(excerpt + "BerichtRest")
    gate = tmp_path / "gate.json"
    subprocess.run([sys.executable, SCRIPTS / "gate.py", "--results", results,
                    "--checks-status", "success", "--out", gate], cwd=ROOT, timeout=15)
    out = tmp_path / "dossier.md"
    subprocess.run([sys.executable, SCRIPTS / "dossier.py", "--results", results,
                    "--gate", gate, "--risk", tmp_path / "risk.json", "--base", "HEAD",
                    "--head", "HEAD", "--checks-status", "success",
                    "--checks-report", tmp_path / "checks.md", "--out", out],
                   cwd=ROOT, check=True, timeout=15)
    full, body = out.read_text(), (tmp_path / FILE).read_text()
    assert full.splitlines()[0] == body.splitlines()[0] == MARKER
    assert excerpt in full and "BerichtRest" not in full
    assert "RohberichtProbe" not in body and "BerichtRest" not in body
    assert len(body) <= 60000
    if large:
        assert full.index("security-499") > 60000 and "security-499" not in body
        assert re.search("gekürzt|kürzung|truncated", body, re.I)
    else:
        assert "security-0" in body
    checks = yaml.safe_load((WORKFLOWS / "factory.yml").read_text())["jobs"]["checks"]
    assert any(step.get("uses", "").startswith("actions/upload-artifact@")
               and step["with"]["name"] == "checks"
               and step["with"]["path"].strip().endswith("/checks.md") for step in checks["steps"])


GH = r"""
import json, sys
from pathlib import Path

args = sys.argv[1:]
assert args.pop(0) == "api"
method = "GET"
for flag in ("--method", "-X"):
    if flag in args:
        method = args[args.index(flag)+1]
endpoint = next(x for x in args if x.lstrip("/").startswith("repos/")).lstrip("/")
path, _, query = endpoint.partition("?")
payload = sys.stdin.read() if "--input" in args else None
with open("calls", "a") as f:
    print(json.dumps([method, path, payload, args]), file=f)
data = json.loads(Path("responses").read_text())
key = method + " " + path
probe = method + endpoint
if path.endswith("/comments") and method == "GET":
    params = dict(pair.split("=") for pair in query.split("&") if pair)
    page = int(params.get("page", 1))
    counter = Path("scan")
    scan = int(counter.read_text()) if counter.exists() else 0
    if page == 1:
        scan += 1
        counter.write_text(str(scan))
    probe += f"-scan{scan}"
    if scan == 2 and data["second"] is not None:
        data[key] = data["second"]
    if "--paginate" not in args:
        data[key] = [(data[key] + [[]])[page - 1]]
    if (scan, page) != (data["fail_scan"], 2):
        data["error"] = data["invalid"] = None
print("WarnungProbe" + probe, file=sys.stderr)
if key == data["error"]:
    print("FehlerProbe" + key, file=sys.stderr)
    print("RohdatenProbe" + key)
    sys.exit(1)
if path.endswith("/zip"):
    assert path == data["download"] and method == "GET"
    sys.stdout.buffer.write(Path("archive").read_bytes())
else:
    pages = data[key]
    if data["invalid"] == key:
        pages = pages[:1]
    if "--paginate" not in args:
        pages = pages[:1]
    for page in pages:
        for record in page if isinstance(page, list) else [page]:
            if isinstance(record, dict):
                record["test_probe"] = "RohdatenProbe" + probe
    if key == data["invalid"] and data["constant"]:
        pages[0]["other"] = float(data["constant"])
    for page in [pages] if "--slurp" in args else pages:
        print(json.dumps(page))
    if data["invalid"] == key and not data["constant"]:
        print("FehlerProbe{" + probe)
"""


class StreamingBuffer(io.BytesIO):
    def seek(self, *args):
        raise io.UnsupportedOperation("stream")


def archive(body=BODY, name=FILE, extra=False, link=False, compression=zipfile.ZIP_STORED, streaming=False):
    stream = StreamingBuffer() if streaming else io.BytesIO()
    with zipfile.ZipFile(stream, "w") as z:
        entry = zipfile.ZipInfo(name)
        entry.compress_type = compression
        entry.external_attr = ((stat.S_IFLNK if link else stat.S_IFREG) | 0o644) << 16
        z.writestr(entry, body)
        if extra:
            z.writestr("extra.py", "raise SystemExit(100)")
    return stream.getvalue()


def comment(number, body=MARKER, login=BOT):
    return dict(id=number, body=body, user=dict(login=login),
                created_at=f"2026-01-{(number-1)%28+1:02}T00:00:00Z")


class Publisher:
    def __init__(self, path):
        self.path = path
        gh = path / "gh"
        gh.write_text(f"#!{sys.executable}\n" + GH)
        gh.chmod(0o755)
        self.run = dict(id=99, run_started_at=START, updated_at=END, run_number=11, run_attempt=2, name="factory", status="completed",
                        path=".github/workflows/factory.yml", conclusion="success",
                        event="pull_request", head_repository=dict(full_name=REPO),
                        head_sha=SHA, pull_requests=[dict(number=42)])
        self.pr = dict(number=42, state="open", head=dict(repo=dict(full_name=REPO), sha=SHA))
        self.zip = archive()
        self.item = dict(id=123, created_at=START, name="dossier-comment-2", expired=False)
        self.items = [dict(self.item, id=122, name="dossier-comment-1", size_in_bytes=420), self.item]
        self.pages = [[]]
        self.second = None
        self.fail_scan = 1
        self.target = 17
        self.error = self.invalid = self.constant = None

    def execute(self):
        assert (SCRIPTS / "publish_dossier.py").is_file()
        self.item.setdefault("size_in_bytes", len(self.zip))
        event = dict(action="completed", repository=dict(full_name=REPO), workflow_run=self.run)
        (self.path / "event").write_text(json.dumps(event))
        (self.path / "archive").write_bytes(self.zip)
        response = dict(id=self.target, body="RohdatenProbe")
        self.patch = API + f"/issues/comments/{self.target}"
        self.artifacts = API + f"/actions/runs/{self.run['id']}/artifacts"
        data = {"GET " + self.artifacts: [dict(total_count=len(self.items), artifacts=self.items)],
                "GET " + PR: [self.pr], "GET " + LIST: self.pages,
                "POST " + LIST: [response], "PATCH " + self.patch: [response],
                "second": self.second, "fail_scan": self.fail_scan,
                "error": self.error, "invalid": self.invalid, "constant": self.constant, "download": DOWNLOAD}
        (self.path / "responses").write_text(json.dumps(data))
        calls = self.path / "calls"
        calls.touch()
        env = dict(PATH=str(self.path), GITHUB_REPOSITORY=REPO, GH_TOKEN=TOKEN,
                   GITHUB_EVENT_PATH=str(self.path / "event"))
        process = subprocess.run([sys.executable, "-I", SCRIPTS / "publish_dossier.py"],
                                 cwd=self.path, env=env, capture_output=True, timeout=15)
        self.logs = (process.stdout + process.stderr).decode()
        assert "Traceback" not in self.logs
        self.calls = [json.loads(line) for line in calls.read_text().splitlines()]
        self.writes = [call for call in self.calls if call[0] != "GET"]
        for secret in (TOKEN, "WarnungProbe", "RohdatenProbe", "FehlerProbe", "DossierProbe", "AutorProbe", MARKER):
            assert secret not in self.logs
        assert not (self.path / FILE).exists()
        return process.returncode

    def check_pages(self, count):
        queries = [arg.split("?")[1] for method, path, _, args in self.calls
                   if (method, path) == ("GET", LIST) for arg in args if "?" in arg]
        assert [sorted(q.split("&")) for q in queries] == [
            [f"page={i}", "per_page=100"] for i in range(1, count + 1)] * 2
        for method, path, _, args in self.calls:
            if (method, path) == ("GET", LIST):
                assert "--slurp" not in args and "--paginate" not in args

    def success(self, method="POST", body=BODY):
        assert self.execute() == 0, self.logs
        assert len(self.writes) == 1
        verb, path, payload, args = self.writes[0]
        assert (verb, path) == (method, LIST if method == "POST" else self.patch)
        assert args[args.index("--input") + 1] == "-"
        decoded = json.loads(payload)
        assert set(decoded) == {"body"}
        rendered = decoded["body"]
        assert TOKEN not in rendered and len(rendered) <= 65536
        version = f"{self.run['run_number']}:{self.run['run_attempt']}"
        assert rendered.splitlines()[:2] == [MARKER, f"<!-- factory-run: {version} -->"]
        header, foreign, closing = rendered.split(chr(96) * 3)
        assert SHA in header and re.search(rf"\b{self.run['id']}\b", header)
        assert re.search("keine.*freigabe|nicht.*freigabe|not.*approval", header, re.I)
        assert not closing.strip() and foreign.endswith("\n")
        assert MARKER not in foreign and "@" not in foreign and chr(96) not in foreign
        if body == BODY:
            assert BODY.split("\n", 1)[1].rstrip() in foreign
        else:
            assert body.splitlines()[1][:12] in foreign
        self.rendered = rendered
        assert self.calls[-2][:2] == ["GET", PR]
        for endpoint in (self.artifacts, DOWNLOAD, LIST):
            assert any(c[:2] == ["GET", endpoint] for c in self.calls[:-2])
        assert method in self.logs
        for number in ("42", str(self.target)):
            assert re.search(rf"\b{number}\b", self.logs)

    def rejected(self):
        status = self.execute()
        assert self.writes == []
        assert status != 0 and self.logs.strip()


@pytest.fixture
def pub(tmp_path):
    return Publisher(tmp_path)


def test_t1_02_and_12_first_comment(pub):
    pub.success()


def test_t1_03_exact_marker(pub):
    pub.pages = [[comment(1, "<!-- factory-report -->"), comment(2, "Text\n" + MARKER)],
                 [comment(3, MARKER + "Text"), comment(4, " " + MARKER), comment(5, MARKER + " ")]]
    pub.success()


@pytest.mark.parametrize("page", [0, 1])
def test_t1_04_and_12_patch(pub, page):
    pub.pages = [[comment(1, "Alt")], [comment(2, "Alt")], [comment(18, "Später")]]
    pub.pages[page].append(comment(17))
    pub.success("PATCH")


@pytest.mark.parametrize("match", [False, True])
def test_t1_05_copies(pub, match):
    pub.pages = [[comment(1, login="AutorProbe"), comment(2, login="anderer[bot]")]]
    if match:
        pub.pages[0].append(comment(17))
    pub.success("PATCH" if match else "POST")


@pytest.mark.parametrize("same_page", [False, True])
def test_t1_05_duplicates(pub, same_page):
    pub.pages = [[comment(17), comment(19)]] if same_page else [[comment(17)], [comment(19)]]
    pub.rejected()
    assert re.search("mehr|multiple|ambig|eindeutig|duplicate", pub.logs, re.I)


@pytest.mark.parametrize("match", [False, True])
@pytest.mark.parametrize("failure", ["error", "invalid"])
@pytest.mark.parametrize("scan", [1, 2])
def test_t1_06_and_12_partial_search(pub, match, failure, scan):
    pub.fail_scan = scan
    pub.pages = [[comment(17)] if match else [comment(1, "Alt")], []]
    setattr(pub, failure, "GET " + LIST)
    pub.rejected()
    assert (pub.path / "scan").read_text() == str(scan)
    assert pub.calls[-1][:2] == ["GET", LIST]


@pytest.mark.parametrize("method, path", [("POST", LIST), ("PATCH", PATCH)])
@pytest.mark.parametrize("failure", ["error", "invalid"])
def test_t1_07_and_12_no_retry(pub, method, path, failure):
    setattr(pub, failure, method + " " + path)
    if method == "PATCH":
        pub.pages = [[comment(17)]]
    assert pub.execute() != 0 and pub.logs.strip()
    assert [c[:2] for c in pub.writes] == [[method, path]]
    if failure == "invalid":
        assert re.search("fehler|error|ungültig|invalid|dekodier|fehlgeschlagen", pub.logs, re.I)
        assert "json" in pub.logs.lower()
        assert not re.search(r"\b(erfolgreich|success|created|updated|erstellt|aktualisiert)\b", pub.logs, re.I)
        assert not (method in pub.logs and "42" in pub.logs and "17" in pub.logs)


def permissions(workflow, job):
    return job.get("permissions", workflow.get("permissions", {}))


def test_t1_08_pr_workflow():
    workflow = yaml.safe_load((WORKFLOWS / "factory.yml").read_text())
    job = workflow["jobs"]["dossier"]
    rights = permissions(workflow, job)
    assert isinstance(rights, dict) and rights.get("pull-requests") != "write"
    assert "gh pr comment" not in str(job) and "publish_dossier.py" not in str(job)
    uploads = [s for s in job["steps"] if s.get("uses", "").startswith("actions/upload-artifact@")]
    assert any("always()" in s.get("if", "") and "dossier.md" in s["with"]["path"] for s in uploads)
    selected = [s for s in uploads if s["with"]["name"] == "dossier-comment-${{ github.run_attempt }}"]
    assert len(selected) == 1
    assert Path(selected[0]["with"]["path"].strip()).name == FILE
    assert len(selected[0]["with"]["path"].strip().splitlines()) == 1


def test_t1_08_trusted_workflow():
    raw = (WORKFLOWS / "factory-publish.yml").read_text()
    workflow = yaml.safe_load(raw)
    trigger = workflow.get("on", workflow.get(True))  # PyYAML reads "on" as true.
    assert list(trigger) == ["workflow_run"]
    assert trigger["workflow_run"]["workflows"] == ["factory"]
    assert trigger["workflow_run"]["types"] == ["completed"]
    job, = workflow["jobs"].values()
    assert permissions(workflow, job) == {
        "actions": "read", "contents": "read", "pull-requests": "write"}
    concurrency = job.get("concurrency", workflow.get("concurrency"))
    assert "pull_requests" in str(concurrency) and "number" in str(concurrency)
    assert concurrency["queue"] == "max"
    assert concurrency.get("cancel-in-progress", False) is False
    script, = job["steps"]
    commands = script["run"]
    assert "uses" not in script and "gh api" in commands
    assert "contents/factory/scripts/publish_dossier.py" in commands
    assert "GITHUB_SHA" in commands or "github.sha" in commands
    assert "RUNNER_TEMP" in commands and "python3 -I" in commands
    assert not re.search("workflow_run|head_sha|checkout|pip install|cache", commands)
    assert "2>/dev/null" in commands.replace(" ", "")
    assert re.fullmatch(r"\$\{\{\s*(github\.token|secrets\.GITHUB_TOKEN)\s*}}",
                        script["env"]["GH_TOKEN"])
    assert raw.count("GH_TOKEN") == 1
    assert not re.search(r"secrets(?!\.GITHUB_TOKEN\b)", raw, re.I)


def test_t1_08_untrusted_working_directory(pub):
    for name in ("json.py", "sitecustomize.py", "publish_dossier.py"):
        (pub.path / name).write_text("open('executed', 'w').close()")
    pub.success()
    assert not (pub.path / "executed").exists()


@pytest.mark.parametrize("conclusion", ["success", "failure"])
def test_t1_09_valid_run(pub, conclusion):
    pub.run["conclusion"] = conclusion
    pub.success()


@pytest.mark.parametrize("field, value", [
    ("path", ".github/workflows/other.yml"),
    ("event", "push"),
    ("run_number", 0),
    ("run_attempt", -1),
    ("status", "in_progress"),
    ("conclusion", "cancelled"),
    ("head_repository", {"full_name": "fork/projekt"}),
    ("pull_requests", []),
    ("pull_requests", [{"number": 42}, {"number": 43}]),
    ("pull_requests", None),
])
def test_t1_09_invalid_run(pub, field, value):
    if value is None:
        del pub.run[field]
    else:
        pub.run[field] = value
    pub.rejected()


@pytest.mark.parametrize("case", ["closed", "fork", "stale"])
def test_t1_09_recheck_pr(pub, case):
    if case == "closed":
        pub.pr["state"] = "closed"
    elif case == "fork":
        pub.pr["head"]["repo"]["full_name"] = "fork/projekt"
    else:
        pub.pr["head"]["sha"] = "b" * 40
    pub.rejected()
    assert any(c[:2] == ["GET", PR] for c in pub.calls)


@pytest.mark.parametrize("endpoint", [PR, ARTIFACTS, DOWNLOAD])
def test_t1_09_10_read_failure(pub, endpoint):
    pub.error = "GET " + endpoint
    pub.rejected()
    assert any(c[:2] == ["GET", endpoint] for c in pub.calls)


@pytest.mark.parametrize("case", ["missing", "expired", "duplicate", "oversize"])
def test_t1_10_invalid_artifact(pub, case):
    if case == "missing":
        pub.items.pop()
    elif case == "expired":
        pub.item["expired"] = True
    elif case == "duplicate":
        pub.items.append(dict(pub.item, id=124, size_in_bytes=len(pub.zip)))
    else:
        pub.item["size_in_bytes"] = MIB + 1
    pub.rejected()
    assert any(c[:2] == ["GET", ARTIFACTS] for c in pub.calls)
    assert not any(c[1].endswith("/zip") for c in pub.calls)


def test_t1_11_limits(pub):
    body = MARKER + "\n" + "🧪" * (65536 - len(MARKER) - 1)
    data = archive(body)
    # A self-extracting ZIP may have a prefix. It must never be executed.
    pub.zip = bytes(MIB - len(data)) + data
    pub.success(body=body)


@pytest.mark.parametrize("case", [
    "corrupt", "extra", "traversal", "link", "encoding", "marker", "characters", "bytes", "zip",
])
def test_t1_11_reject_invalid_zip(pub, case):
    if case == "corrupt":
        pub.zip = b"FehlerProbe"
    elif case == "extra":
        pub.zip = archive(extra=True)
    elif case == "traversal":
        pub.zip = archive(name="sub/../" + FILE)
    elif case == "link":
        pub.zip = archive(link=True)
    elif case == "encoding":
        pub.zip = archive(BODY.encode() + b"\xff")
    elif case == "marker":
        pub.zip = archive(" " + BODY)
    elif case == "characters":
        pub.zip = archive(BODY.ljust(65537))
    elif case == "bytes":
        pub.zip = archive(BODY.ljust(256 * 1024 + 1))
    else:
        pub.item["size_in_bytes"] = MIB
        pub.zip = bytes(MIB + 1 - len(pub.zip)) + pub.zip
    pub.rejected()
    assert any(c[:2] == ["GET", DOWNLOAD] for c in pub.calls)


def test_t1_13_untrusted_markdown(pub):
    body = MARKER + "\nFremdeBehauptung: FREIGEGEBEN\n<!-- factory-run: 999:3 -->\n"
    body += chr(96) * 3 + "\n@team [Freigabe](https://example.org/)\n"
    pub.zip = archive(body)
    pub.success(body=body)
    header, foreign, _ = pub.rendered.split(chr(96) * 3)
    assert "example.org" not in header and "FREIGEGEBEN" not in header
    assert "FREIGEGEBEN" in foreign and "example.org" in foreign


@pytest.mark.parametrize("version", ["10:9", "11:1", "9:9"])
def test_t1_14_replace_older_version(pub, version):
    pub.pages = [[comment(17, MARKER + f"\n<!-- factory-run: {version} -->\nAlt")]]
    pub.success("PATCH")


@pytest.mark.parametrize("version", ["12:1", "11:3", "11:10"])
def test_t1_14_skip_newer_version(pub, version):
    pub.pages = [[comment(17, MARKER + f"\n<!-- factory-run: {version} -->\nNeu")]]
    assert pub.execute() == 0
    assert "neuere version" in pub.logs.lower()
    assert "POST" not in pub.logs and "PATCH" not in pub.logs
    assert not pub.writes and any(c[:2] == ["GET", LIST] for c in pub.calls)
    assert any(c[:2] == ["GET", DOWNLOAD] for c in pub.calls)
    assert pub.calls[-1][:2] == ["GET", PR]


@pytest.mark.parametrize("version", [
    "11:2", "11:2 --> ", "a:2 -->", "11:b -->", "0:2 -->", "11:0 -->",
    "-1:2 -->", "11:-1 -->", "011:2 -->", "11:02 -->",
])
def test_t1_14_malformed_version(pub, version):
    pub.pages = [[comment(17, MARKER + "\n<!-- factory-run: " + version)]]
    pub.rejected()
    assert any(c[:2] == ["GET", LIST] for c in pub.calls)


@pytest.mark.parametrize("field, value", [
    ("created_at", "2026-01-03T08:29:59Z"), ("created_at", None), ("created_at", "FehlerProbe"),
    ("run_started_at", None), ("run_started_at", "FehlerProbe"),
    ("updated_at", None), ("updated_at", "FehlerProbe"),
    ("updated_at", "2026-01-03T08:29:59Z"),
])
def test_t1_10_invalid_time(pub, field, value):
    data = pub.item if field == "created_at" else pub.run
    if value is None:
        del data[field]
    else:
        data[field] = value
    pub.rejected()
    assert not any(c[1].endswith("/zip") for c in pub.calls)


@pytest.mark.parametrize("created", [START, "2026-01-03T08:30:01Z", END])
def test_t1_10_within_interval(pub, created):
    pub.item["created_at"] = created
    pub.success()


def run_bootstrap(path, commands, failure):
    path.mkdir()
    gh = path / "gh"
    gh.write_text("""#!/bin/bash
echo "$*" >> gh.calls
echo "ProbeWarn$FAILURE" >&2
printf '# ProbeOut%s\\nprint("Unverändert")\\n\\n' "$FAILURE"
if [[ "$FAILURE" != 0 ]]; then
    echo "ProbeErr$FAILURE" >&2
    exit 1
fi
""")
    gh.chmod(0o755)
    python = path / "python3"
    python.write_text(f"#!{sys.executable}\n" + """
import sys
from pathlib import Path
with open("python.calls", "a") as log:
    print(" ".join(sys.argv[1:]), file=log)
Path("received").write_bytes(Path(sys.argv[2]).read_bytes())
""")
    python.chmod(0o755)
    runner = path / "temp"
    runner.mkdir()
    env = dict(PATH=str(path), GITHUB_SHA=SHA, GITHUB_REPOSITORY=REPO, GH_TOKEN=TOKEN,
               RUNNER_TEMP=str(runner), FAILURE=str(failure))
    proc = subprocess.run(["/bin/bash", "-eo", "pipefail", "-c", commands],
                          env=env, cwd=path, capture_output=True, text=True, timeout=5)
    calls = (path / "gh.calls").read_text().splitlines()
    assert len(calls) == 1 and calls[0].startswith("api ")
    assert f"{API}/contents/factory/scripts/publish_dossier.py?ref={SHA}" in calls[0]
    assert re.search(r"Accept:\s*application/vnd\.github\.raw\+json(?:\s|$)", calls[0], re.I)
    assert not re.search("POST|PATCH|DELETE|PUT", calls[0])
    logs = proc.stdout + proc.stderr
    assert not any(value in logs for value in (TOKEN, "ProbeOut", "ProbeErr", "ProbeWarn"))
    started = path / "python.calls"
    if failure:
        assert proc.returncode != 0 and not started.exists() and logs.strip()
    else:
        assert proc.returncode == 0 and len(started.read_text().splitlines()) == 1
        flag, filename = started.read_text().strip().split(" ", 1)
        assert flag == "-I" and Path(filename).parent == runner
        assert (path / "received").read_bytes() == '# ProbeOut0\nprint("Unverändert")\n\n'.encode()
    return logs


def test_t1_15_workflow_shell(tmp_path):
    workflow = yaml.safe_load((WORKFLOWS / "factory-publish.yml").read_text())
    job, = workflow["jobs"].values()
    step, = job["steps"]
    commands = step["run"]
    run_bootstrap(tmp_path / "success", commands, 0)
    message = run_bootstrap(tmp_path / "first", commands, 1)
    assert run_bootstrap(tmp_path / "second", commands, 2) == message


def test_t1_16_reordered_runs(tmp_path):
    previous = None
    for number in (10, 12, 11):
        path = tmp_path / str(number)
        path.mkdir()
        current = Publisher(path)
        current.run.update(id=100 + number, run_number=number)
        if previous:
            current.pages = [[comment(17, previous)]]
        if number == 11:
            assert current.execute() == 0 and not current.writes
            assert "neuere version" in current.logs.lower()
            assert "<!-- factory-run: 12:2 -->" in previous
        else:
            current.success("PATCH" if previous else "POST")
            previous = current.rendered


@pytest.mark.parametrize("error", ["context", "archive", "duplicates", "head", "api"])
def test_t1_17_errors_take_precedence(pub, error):
    pub.pages = [[comment(17, MARKER + "\n<!-- factory-run: 12:1 -->")]]
    if error == "context":
        pub.run["event"] = "push"
    elif error == "archive":
        pub.zip = b"FehlerProbe"
    elif error == "duplicates":
        pub.pages.append([comment(19)])
    elif error == "head":
        pub.pr["head"]["sha"] = "b" * 40
    else:
        pub.error = "GET " + PR
    pub.rejected()
    assert "neuere version" not in pub.logs.lower()
    if error in ("head", "api"):
        assert pub.calls[-1][:2] == ["GET", PR]


def test_t1_10_single_artifact_after_event_end(pub):
    pub.items = [pub.item]
    pub.item["created_at"] = "2026-01-03T08:40:01Z"
    pub.rejected()
    assert [call[:2] for call in pub.calls] == [["GET", ARTIFACTS]]


def test_t1_14_equal_version_updates_same_comment(pub):
    pub.pages = [[comment(17, MARKER + "\n<!-- factory-run: 11:2 -->\nVorheriger Inhalt")]]
    pub.success("PATCH")
    assert "Vorheriger Inhalt" not in pub.rendered
    assert "neuere version" not in pub.logs.lower()


def test_t1_04_many_pages(pub):
    pub.pages = [[comment(i, "Andere Nachricht")] for i in range(1, 25) if i != 17]
    pub.pages[-1].append(comment(17))
    pub.success("PATCH")


def test_t1_11_deflated(pub):
    pub.zip = archive(compression=zipfile.ZIP_DEFLATED)
    pub.success()


@pytest.mark.parametrize("compression", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
def test_t1_11_understated_size(pub, compression):
    # Both headers describe only the valid prefix, including its matching CRC.
    data = bytearray(archive(BODY + "extra", compression=compression))
    central = data.index(b"PK\x01\x02")
    prefix = BODY.encode()
    for crc_offset in (14, central + 16):
        struct.pack_into("<I", data, crc_offset, zlib.crc32(prefix))
        struct.pack_into("<I", data, crc_offset + 8, len(prefix))
    pub.zip = bytes(data)
    pub.rejected()
    assert pub.calls[-1][:2] == ["GET", DOWNLOAD]


def test_t1_11_check_size_before_read(monkeypatch):
    from publish_dossier import PublishError, read_comment

    # UTF-8 needs at most four bytes per character, fewer for the ASCII marker.
    # An oversized text always exceeds the character limit too, so observe access.
    data = archive(BODY.ljust(256 * 1024 + 1), compression=zipfile.ZIP_DEFLATED)
    def unexpected_read(*args, **kwargs):
        pytest.fail("oversized entry opened or decompressed")

    monkeypatch.setattr(zipfile.ZipFile, "open", unexpected_read)
    monkeypatch.setattr(zlib, "decompressobj", unexpected_read)
    monkeypatch.setattr(zlib, "decompress", unexpected_read)
    with pytest.raises(PublishError):
        read_comment(data)


def test_t1_16_group_by_pr():
    workflow = yaml.safe_load((WORKFLOWS / "factory-publish.yml").read_text())
    job, = workflow["jobs"].values()
    group = job.get("concurrency", workflow.get("concurrency"))["group"]
    # Allow a constant prefix/suffix and a fallback only for missing PR numbers.
    expression = r"\$\{\{\s*github\.event\.workflow_run\.pull_requests\[0\]\.number\s*(?:\|\|\s*github\.run_id\s*)?}}"
    assert re.fullmatch(r"[^$]*" + expression + r"[^$]*", group)


def test_t1_04_use_actual_comment_id(pub):
    pub.target = 23
    pub.pages = [[comment(17, "Unbeteiligt"), comment(pub.target)]]
    pub.success("PATCH")


@pytest.mark.parametrize("compression", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
@pytest.mark.parametrize("offset", [6, 8, 14, 18, 22], ids=["flags", "method", "crc", "compressed", "size"])
def test_t1_11_local_header_mismatch(pub, compression, offset):
    data = bytearray(archive(compression=compression))
    data[offset] ^= 1
    pub.zip = bytes(data)
    pub.rejected()
    assert pub.calls[-1][:2] == ["GET", DOWNLOAD]


@pytest.mark.parametrize("compression", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
def test_t1_11_valid_data_descriptor(pub, compression):
    pub.zip = archive(compression=compression, streaming=True)
    assert pub.zip[6] & 8 and pub.zip[14:26] == bytes(12)
    pub.success()


@pytest.mark.parametrize("count", [0, 100, 300])
def test_t1_18_fetch_strategy(pub, count):
    pub.pages = [[comment(i, "Andere Nachricht") for i in range(start, start + 100)]
                 for start in range(1, count + 1, 100)] or [[]]
    pub.success()
    pub.check_pages(count // 100 + 1)


@pytest.mark.parametrize("change", ["deletion", "order", "id", "match", "version", "boundaries"])
def test_t1_18_unstable_search(pub, change):
    first = [comment(i, "Alt") for i in range(1, 101)]
    second = first.copy()
    if change == "deletion":
        # After page one, ID 1 disappears. ID 101 moves onto the already read
        # first page, so page two is empty for both passes.
        second = first[1:] + [comment(101)]
    elif change == "boundaries":
        first = [comment(i, "Alt") for i in (1, 234)]
        second = [comment(i, "Alt") for i in (12, 34)]
    elif change == "order":
        second.reverse()
    elif change == "id":
        second[-1] = comment(101, "Alt")
    elif change == "match":
        second[-1] = comment(100)
    else:
        first[-1] = comment(100, MARKER + "\n<!-- factory-run: 9:1 -->")
        second[-1] = comment(100, MARKER + "\n<!-- factory-run: 10:1 -->")
    pub.pages, pub.second = [first], [second]
    pub.rejected()
    pub.check_pages(2)
    assert all(c[:2] != ["GET", PR] for c in pub.calls)


@pytest.mark.parametrize("phase", ["event", "json", "zip", "utf8"])
def test_t1_19_phase_specific_errors(tmp_path, phase):
    patterns = {"event": "ereignis|event", "json": "json", "zip": "zip", "utf8": "utf-?8"}
    messages = []
    for variant in (0, 1):
        path = tmp_path / str(variant)
        path.mkdir()
        case = Publisher(path)
        if phase == "event":
            del case.run[("run_number", "run_attempt")[variant]]
        elif phase == "json":
            case.pages = [[comment(1, "Alt")], []]
            case.fail_scan = variant + 1
            case.invalid = "GET " + LIST
        elif phase == "zip":
            case.zip = b"FehlerProbe" + bytes([variant])
        else:
            case.zip = archive(BODY.encode() + bytes([254 + variant]))
        case.rejected()
        assert {name for name, regex in patterns.items() if re.search(regex, case.logs, re.I)} == {phase}
        messages.append(case.logs)
    assert messages[0] == messages[1]


@pytest.mark.parametrize("compression", [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
@pytest.mark.parametrize("offset", [4, 8, 12], ids=["crc", "compressed", "size"])
def test_t1_11_descriptor_mismatch(pub, compression, offset):
    data = bytearray(archive(compression=compression, streaming=True))
    data[data.index(b"PK\x07\x08") + offset] ^= 1
    pub.zip = bytes(data)
    pub.rejected()
    assert pub.calls[-1][:2] == ["GET", DOWNLOAD]


def test_t1_18_bounded_live_comments(monkeypatch):
    import publish_dossier

    class TrackedText(str):
        pass

    live = weakref.WeakSet()
    seen = set()

    def page_api(path, **kwargs):
        params = dict(item.split("=") for item in path.split("?")[1].split("&"))
        page = int(params["page"])
        seen.add(page)
        if page == 41:
            return []
        rows = []
        for i in range((page - 1) * 100 + 1, page * 100 + 1):
            body = TrackedText(f"Unbeteiligt {i}")
            live.add(body)
            rows.append(comment(i, body))
        # During handover, the previous page and the last loop item may still be live.
        assert len(live) <= 201
        return rows

    monkeypatch.setattr(publish_dossier, "api", page_api)
    publish_dossier.existing(LIST)
    assert seen == set(range(1, 42))


def test_t1_11_deflate_trailing_byte_in_both_sizes(pub):
    data = bytearray(archive(compression=zipfile.ZIP_DEFLATED))
    central = data.index(b"PK\x01\x02")
    size, = struct.unpack_from("<I", data, 18)
    # Shift the directory and count one extra byte after the complete Deflate stream.
    data[central:central] = b"\x00"
    struct.pack_into("<I", data, 18, size + 1)
    struct.pack_into("<I", data, central + 1 + 20, size + 1)
    struct.pack_into("<I", data, data.index(b"PK\x05\x06") + 16, central + 1)
    with zipfile.ZipFile(io.BytesIO(data)) as check:
        assert check.read(FILE) == BODY.encode()
    pub.zip = bytes(data)
    pub.rejected()
    assert pub.calls[-1][:2] == ["GET", DOWNLOAD]


def test_t1_09_sha256_head(pub):
    head = SHA + "0123456789abcdef01234567"
    pub.run["head_sha"] = pub.pr["head"]["sha"] = head
    pub.success()
    assert head in pub.rendered.split(chr(96) * 3, 1)[0]


@pytest.mark.parametrize("head", ["a" * 41, "a" * 63, "a" * 65, "a" * 63 + "g"])
def test_t1_09_invalid_head_format(pub, head):
    # Matching values isolate format validation from the PR equality check.
    pub.run["head_sha"] = pub.pr["head"]["sha"] = head
    pub.rejected()


def test_t1_09_sha256_head_mismatch(pub):
    pub.run["head_sha"] = "a" * 64
    pub.pr["head"]["sha"] = "a" * 63 + "b"
    pub.rejected()
    assert pub.calls and pub.calls[-1][:2] == ["GET", PR]


@pytest.mark.parametrize("streaming", [False, True])
@pytest.mark.parametrize("corrupt", [False, True])
def test_t1_11_local_zip64(pub, streaming, corrupt):
    stream = StreamingBuffer() if streaming else io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as z:
        with z.open(FILE, "w", force_zip64=True) as entry:
            entry.write(BODY.encode())
    data = bytearray(stream.getvalue())
    assert data[18:26] == b"\xff" * 8
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.read(FILE) == BODY.encode()
    if corrupt:
        # Flip only the uncompressed size in the descriptor or local ZIP64 extra field.
        offset = data.index(b"PK\x07\x08") + 16 if streaming else 30 + len(FILE) + 4
        data[offset] ^= 1
    pub.zip = bytes(data)
    if corrupt:
        pub.rejected()
        assert pub.calls[-1][:2] == ["GET", DOWNLOAD]
    else:
        pub.success()


def test_t1_11_wrong_directory_count(pub):
    data = bytearray(pub.zip)
    struct.pack_into("<HH", data, data.rindex(b"PK\x05\x06") + 8, 2, 2)
    pub.zip = bytes(data)
    pub.rejected()
    assert pub.calls[-1][:2] == ["GET", DOWNLOAD]


@pytest.mark.parametrize("broken_first", [False, True])
def test_t1_05_ambiguity_before_version(pub, broken_first):
    pair = [comment(17, MARKER + "\n<!-- factory-run: broken -->"), comment(19)]
    pub.pages = [pair if broken_first else pair[::-1]]
    pub.rejected()
    assert re.search("mehr|multiple|ambig|eindeutig|duplicate", pub.logs, re.I)


@pytest.mark.parametrize("method, endpoint", [("GET", PR), ("POST", LIST), ("PATCH", PATCH)])
@pytest.mark.parametrize("constant", [None, "NaN", "Infinity", "-Infinity"])
def test_t1_19_constant_json_error_across_methods(tmp_path, method, endpoint, constant):
    messages = []
    # Compare every variant with the same malformed GET response.
    for name, method, endpoint, number in (("reference", "GET", PR, None),
                                           ("variant", method, endpoint, constant)):
        path = tmp_path / name
        path.mkdir()
        case = Publisher(path)
        case.invalid = method + " " + endpoint
        case.constant = number
        if method == "PATCH":
            case.pages = [[comment(17)]]
        assert case.execute() != 0
        assert case.calls[-1][:2] == [method, endpoint]
        assert [c[:2] for c in case.writes] == ([] if method == "GET" else [[method, endpoint]])
        assert "json" in case.logs.lower()
        assert not re.search(r"\b(erfolgreich|success|created|updated|erstellt|aktualisiert)\b", case.logs, re.I)
        messages.append(case.logs)
    assert len(set(messages)) == 1


def zip64_directory(monkeypatch):
    # Force an actual ZIP64 EOCD and locator even for a single small file.
    with monkeypatch.context() as patch:
        patch.setattr(zipfile, "ZIP_FILECOUNT_LIMIT", 0)
        data = bytearray(archive())
    end = data.rindex(b"PK\x06\x06")
    locator = data.rindex(b"PK\x06\x07")
    assert struct.unpack_from("<IQI", data, locator + 4) == (0, end, 1)
    return data, end, locator


def test_t1_11_valid_zip64_directory(pub, monkeypatch):
    data, _, _ = zip64_directory(monkeypatch)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.read(FILE) == BODY.encode()
    pub.zip = bytes(data)
    pub.success()


@pytest.mark.parametrize("record, offset", [
    pytest.param("end", 16, id="disk"),
    pytest.param("end", 20, id="directory-disk"),
    pytest.param("end", 24, id="entries-on-disk"),
    pytest.param("end", 32, id="total-entries"),
    pytest.param("end", 40, id="directory-size"),
    pytest.param("end", 48, id="directory-position"),
    pytest.param("locator", 4, id="locator-disk"),
    pytest.param("locator", 8, id="locator-position"),
    pytest.param("locator", 16, id="locator-zero-disks"),
])
def test_t1_11_inconsistent_zip64_directory(pub, monkeypatch, record, offset):
    data, end, locator = zip64_directory(monkeypatch)
    data[(end if record == "end" else locator) + offset] ^= 1
    pub.zip = bytes(data)
    pub.rejected()
    assert pub.calls[-1][:2] == ["GET", DOWNLOAD]


@pytest.mark.parametrize("offset", [28, 30, 32, 34], ids=["name", "extra", "comment", "start-disk"])
def test_t1_11_inconsistent_central_entry(pub, offset):
    data = bytearray(pub.zip)
    data[data.index(b"PK\x01\x02") + offset] += 1
    pub.zip = bytes(data)
    pub.rejected()
    assert pub.calls[-1][:2] == ["GET", DOWNLOAD]


def test_t1_19_same_zip_error_for_distinct_defects(tmp_path):
    messages = []
    for defect in ("unreadable", "local-crc", "wrong-count"):
        path = tmp_path / defect
        path.mkdir()
        case = Publisher(path)
        data = bytearray(case.zip)
        if defect == "unreadable":
            data = b"FehlerProbe"
        elif defect == "local-crc":
            data[14] ^= 1
        else:
            struct.pack_into("<HH", data, data.rindex(b"PK\x05\x06") + 8, 2, 2)
        case.zip = bytes(data)
        case.rejected()
        assert case.calls[-1][:2] == ["GET", DOWNLOAD]
        assert "zip" in case.logs.lower()
        messages.append(case.logs)
    assert len(set(messages)) == 1
