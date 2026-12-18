from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from check_approval import evaluate_reviews
from check_plan import check
from common import active_profile, load_config
from escalate import needs_escalation
from extract_result import extract_json_block, failed, normalize
from gate import evaluate
from mermaid_diff import diff_flowchart, diff_markdown, parse
from risk import classify

CFG = load_config()
THEMATTCODE = active_profile(CFG, "themattcode")
ITDESIGN = active_profile(CFG, "itdesign")


def test_template_profile_selection(monkeypatch):
    monkeypatch.delenv("FACTORY_PROFILE", raising=False)
    assert CFG["active_profile"] == "themattcode"
    assert active_profile(CFG) == THEMATTCODE
    assert active_profile({**CFG, "active_profile": "itdesign"}) == ITDESIGN
    without_default = CFG.copy()
    del without_default["active_profile"]
    assert active_profile(without_default) == THEMATTCODE
    assert THEMATTCODE["engine"] == "claude"
    assert ITDESIGN["engine"] == "codex"

    monkeypatch.setenv("FACTORY_PROFILE", "itdesign")
    assert active_profile(CFG) == ITDESIGN
    assert active_profile(CFG, "themattcode") == THEMATTCODE
    with pytest.raises(SystemExit, match="Unbekanntes Profil: unbekannt"):
        active_profile(CFG, "unbekannt")
    monkeypatch.setenv("FACTORY_PROFILE", "unbekannt")
    with pytest.raises(SystemExit, match="Unbekanntes Profil: unbekannt"):
        active_profile(CFG)


def result(reviewer, *findings, verdict="pass"):
    return {"reviewer": reviewer, "stage": "code", "verdict": verdict,
            "checked_scope": ["Regeln geprüft gegen Diff"], "findings": list(findings)}


def finding(fid, sev, level="code"):
    return {"id": fid, "severity": sev, "rule": "X1", "title": "t", "evidence": "e", "plan_level": level}


# ---------- Mermaid-Diff ----------
OLD = """flowchart TB
  web[Web-App]
  api[API]
  db[(Datenbank)]
  exp[Legacy-Export]
  web --> api
  api --> db
  db --> exp"""
NEW = """flowchart TB
  web[Web-App]
  auth[Auth-Service]
  api[API v2]
  db[(Datenbank)]
  web --> auth
  auth -->|Token| api
  api --> db"""


def test_parse_nodes_and_edges():
    g = parse(NEW)
    assert set(g.nodes) == {"web", "auth", "api", "db"}
    assert ("auth", "api") in g.edges and g.edges[("auth", "api")][1] == "Token"


def test_diff_marks_added_changed_removed():
    diagram, stats = diff_flowchart(OLD, NEW)
    assert stats == {"neu": 1, "geaendert": 1, "entfernt": 1, "kanten_neu": 2, "kanten_entfernt": 2}
    assert "class auth neu" in diagram
    assert "class api geaendert" in diagram
    assert "class exp entfernt" in diagram
    assert "exp[Legacy-Export]" in diagram


def test_diff_markdown_side_by_side_for_other_types():
    old = "```mermaid\nsequenceDiagram\n  A->>B: x\n```"
    new = "```mermaid\nsequenceDiagram\n  A->>B: y\n```"
    (item,) = diff_markdown(old, new)
    assert item["mode"] == "side_by_side"


def test_unchanged_blocks_are_skipped():
    md = "```mermaid\n" + OLD + "\n```"
    assert diff_markdown(md, md) == []


# ---------- Ergebnisprüfung (fail-closed) ----------
def test_extract_last_json_block():
    text = 'bla\n```json\n{"a": 1}\n```\nmehr\n```json\n{"a": 2}\n```'
    assert extract_json_block(text) == {"a": 2}


def test_missing_block_raises():
    with pytest.raises(ValueError):
        extract_json_block("kein json")


def test_verdict_forced_to_fail_on_major():
    data = result("security", finding("security-1", "major"), verdict="pass")
    assert normalize(data, "security", "code")["verdict"] == "fail"


def test_empty_scope_is_invalid():
    data = result("quality")
    data["checked_scope"] = []
    with pytest.raises(Exception):
        normalize(data, "quality", "code")


def test_wrong_reviewer_rejected():
    with pytest.raises(ValueError):
        normalize(result("quality"), "security", "code")


def test_failed_result_is_blocker():
    r = failed("architecture", "code", "kaputt")
    assert r["invalid"] and r["findings"][0]["severity"] == "blocker"


# ---------- Gate ----------
ALL = ["architecture", "security", "quality"]


def test_gate_pass():
    res = {r: result(r) for r in ALL}
    assert evaluate(res, THEMATTCODE, ALL, [])["status"] == "pass"


def test_gate_missing_reviewer_fails():
    res = {r: result(r) for r in ALL[:2]}
    assert evaluate(res, THEMATTCODE, ALL, [])["status"] == "fail"


def test_major_blocks_only_in_itdesign():
    res = {r: result(r) for r in ALL}
    res["quality"] = result("quality", finding("quality-1", "major"), verdict="fail")
    assert evaluate(res, THEMATTCODE, ALL, [])["status"] == "pass"
    assert evaluate(res, ITDESIGN, ALL, [])["status"] == "fail"


def test_acceptance_unblocks_and_flags_blocker_override():
    res = {r: result(r) for r in ALL}
    res["security"] = result("security", finding("security-1", "blocker"), verdict="fail")
    acc = [{"finding_id": "security-1", "begruendung": "intern", "akzeptiert_von": "Max"}]
    gate = evaluate(res, ITDESIGN, ALL, acc)
    assert gate["status"] == "pass" and gate["blocker_override"]


def test_invalid_output_cannot_be_accepted():
    res = {r: result(r) for r in ALL}
    res["security"] = failed("security", "code", "leer")
    acc = [{"finding_id": "security-ungueltig", "begruendung": "x", "akzeptiert_von": "y"}]
    assert evaluate(res, ITDESIGN, ALL, acc)["status"] == "fail"


def test_red_checks_fail_gate():
    res = {r: result(r) for r in ALL}
    assert evaluate(res, THEMATTCODE, ALL, [], checks_ok=False)["status"] == "fail"


# ---------- Risiko ----------
def test_risk_plan_stage_and_depth():
    r = classify(["docs/plan/2-architektur.md"], CFG, ITDESIGN)
    assert r["stage"] == "plan" and r["depth"] == "full" and "architecture" in r["tags"]


def test_risk_light_for_docs_only():
    r = classify(["src/README.md"], CFG, ITDESIGN)
    assert r["depth"] == "light" and r["stage"] == "code"


def test_human_review_modes():
    assert classify(["src/a.py"], CFG, THEMATTCODE)["human_review"] is False
    assert classify(["src/a.py"], CFG, ITDESIGN)["human_review"] is True
    optin = {**ITDESIGN, "human_review": "opt-in"}
    assert classify(["src/a.py"], CFG, optin)["human_review"] is False
    assert classify(["src/a.py"], CFG, optin, ["factory:human-review"])["human_review"] is True
    assert classify(["src/auth/login.py"], CFG, optin)["human_review"] is True


# ---------- Planung ----------
PLAN = Path(__file__).resolve().parents[2] / "docs" / "vorlagen" / "plan"


def test_template_plan_ok_in_plan_stage():
    errors, _ = check(PLAN, "plan", True, 3)
    assert errors == []


def test_draft_plan_blocks_code_stage_when_required():
    errors, _ = check(PLAN, "code", True, 3)
    assert any("ready" in e for e in errors)


def test_open_critical_question_and_escalation(tmp_path):
    for f in PLAN.glob("*.md"):
        (tmp_path / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "offene-fragen.yaml").write_text(
        "fragen:\n- id: F-1\n  ebene: architektur\n  frage: x\n  kritisch: true\n  runde: 4\n  status: offen\n",
        encoding="utf-8")
    errors, _ = check(tmp_path, "code", False, 3)
    assert any("critical question" in e for e in errors)
    assert any("Escalate" in e for e in errors)


def test_missing_test_coverage(tmp_path):
    for f in PLAN.glob("*.md"):
        (tmp_path / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    feats = (tmp_path / "3-features.md").read_text(encoding="utf-8") + "\n- **AK-3:** neu\n"
    (tmp_path / "3-features.md").write_text(feats, encoding="utf-8")
    errors, warnings = check(tmp_path, "plan", True, 3)
    assert any("AK-3" in w for w in warnings)


# ---------- Freigabe ----------
def review(user, state, sha="abc", body="Reviewed: Data flow and tests T-1 to T-3"):
    return {"user": {"login": user}, "state": state, "commit_id": sha, "body": body}


def test_english_approval_marker():
    marker = ITDESIGN["approval_marker"]
    assert marker == "Reviewed:"
    assert evaluate_reviews([review("owner", "APPROVED")], "abc", ["owner"], marker)[0]
    previous = review("owner", "APPROVED", body="Geprüft: Data flow and validation")
    assert not evaluate_reviews([previous], "abc", ["owner"], marker)[0]


def test_valid_approval():
    ok, _ = evaluate_reviews([review("chef", "APPROVED")], "abc", ["chef"], "Reviewed:")
    assert ok


def test_approval_without_marker_does_not_count():
    ok, msgs = evaluate_reviews([review("chef", "APPROVED", body="lgtm")], "abc", ["chef"], "Reviewed:")
    assert not ok and any("is invalid" in m for m in msgs)


def test_stale_or_unauthorized_approval():
    assert not evaluate_reviews([review("chef", "APPROVED", sha="old")], "abc", ["chef"], "Reviewed:")[0]
    assert not evaluate_reviews([review("fremd", "APPROVED")], "abc", ["chef"], "Reviewed:")[0]


def test_no_approvers_configured():
    assert not evaluate_reviews([review("chef", "APPROVED")], "abc", [], "Reviewed:")[0]


# ---------- Eskalation ----------
def test_escalation_only_when_gate_green_and_waiting():
    now = datetime.now(timezone.utc)
    old = (now - timedelta(hours=30)).isoformat()
    pr = {"updatedAt": old, "statusCheckRollup": [
        {"name": "factory-gate", "conclusion": "SUCCESS"},
        {"name": "factory-human-approval", "conclusion": "FAILURE"}]}
    assert needs_escalation(pr, 24, now)
    pr["statusCheckRollup"][0]["conclusion"] = "FAILURE"
    assert not needs_escalation(pr, 24, now)
