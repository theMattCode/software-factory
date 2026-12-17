"""T-01 / T-18: complete internal projections before handoff to a recipient."""
import pytest

from broker_visibility import visible_decisions, visible_detail


HEALTHY = dict(available=True, broker_verified=True, count_reliable=True)
DECISION_FIELDS = ("project", "pr", "finding", "proposal", "reason")


@pytest.fixture
def decisions():
    return [
        dict(profile=profile, project=f"project-{n}", pr=n, finding=f"finding-{n}",
             proposal=f"proposal-{n}", reason=f"reason-{n}", run=f"run-{n}",
             raw={"private": f"internal-{n}"}, recipient="cli")
        for n, profile in enumerate(("itdesign", "itdesign", "themattcode"), 1)
    ]


def details(rows):
    return [{field: row[field] for field in DECISION_FIELDS} for row in rows]


def assert_views(rows, company, personal):
    expected = {
        "cli": {"details": details(rows)},
        "codex": {"details": details(company), "other_count": len(rows) - len(company)},
        "claude": {"details": details(personal), "other_count": len(rows) - len(personal)},
        "system": {"total": len(rows)},
        "unknown": {"total": len(rows)},
        None: {"total": len(rows)},
    }
    for recipient, view in expected.items():
        assert visible_decisions(recipient, rows, **HEALTHY) == view


def test_overview_recomputed_after_decision_without_leaking_extra_fields(decisions):
    assert_views(decisions, decisions[:2], decisions[2:])
    decisions.pop()
    assert_views(decisions, decisions[:2], [])
    assert_views([], [], [])


@pytest.mark.parametrize("profile", [None, "ITDESIGN", "conflict"])
def test_unresolved_profile_details_stay_local(decisions, profile):
    decisions[0]["profile"] = profile
    assert_views(decisions, decisions[1:2], decisions[2:])
    for recipient in ("codex", "claude"):
        assert visible_detail(recipient, decisions, "decision", decisions[0],
                              **HEALTHY) == {"other_count": 2}


@pytest.mark.parametrize("recipient", ["cli", "codex", "claude", "system", None, "unknown"])
@pytest.mark.parametrize("field", ["available", "broker_verified", "count_reliable"])
def test_unreliable_context_suppresses_even_cached_counts(decisions, recipient, field):
    assert visible_decisions(recipient, decisions, **HEALTHY) != {"local_error": True}
    for invalid in (False, None, 1, "true"):
        context = {**HEALTHY, field: invalid}
        assert visible_decisions(recipient, decisions, **context) == {"local_error": True}
        assert visible_detail(recipient, decisions, "decision", decisions[0],
                              **context) == {"local_error": True}


@pytest.mark.parametrize("kind, fields", [
    ("decision", DECISION_FIELDS),
    ("preview", ("preview",)),
    ("error", ("step", "cause", "status")),
    ("version_conflict", ("step", "cause", "status")),
])
def test_detail_queries_never_split_foreign_count_by_project_or_run(decisions, kind, fields):
    for row in decisions:
        record = dict(row, preview="preview", step="review", cause="invalid", status="blocked")
        expected = {"detail": {field: record[field] for field in fields}}
        allowed, foreign, count = (("codex", "claude", 2) if row["profile"] == "itdesign"
                                   else ("claude", "codex", 1))
        for recipient in ("cli", allowed):
            assert visible_detail(recipient, decisions, kind, record, **HEALTHY) == expected
        assert visible_detail(foreign, decisions, kind, record, **HEALTHY) == {"other_count": count}
        for recipient in ("system", None, "unknown"):
            assert visible_detail(recipient, decisions, kind, record, **HEALTHY) == {"total": 3}


@pytest.mark.parametrize("field, invalid", [
    ("project", {"foreign": "secret"}), ("pr", True), ("reason", ["secret"]),
])
def test_allowed_field_cannot_smuggle_structured_data(decisions, field, invalid):
    decisions[0][field] = invalid
    for recipient in ("cli", "codex"):
        assert visible_decisions(recipient, decisions, **HEALTHY) == {"local_error": True}
        assert visible_detail(recipient, decisions, "decision", decisions[0],
                              **HEALTHY) == {"local_error": True}
