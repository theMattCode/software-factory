"""Eskalation: Pull Requests mit grünem Gate, die zu lange auf die menschliche Freigabe warten.

Ein Timeout gibt nie automatisch frei. Er erzeugt einen Kommentar an die Vertretung.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone

from common import active_profile, load_config

MARK = "<!-- factory-eskalation -->"


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def needs_escalation(pr: dict, hours: int, now: datetime) -> bool:
    checks = {c.get("name"): (c.get("conclusion") or c.get("state") or "").upper()
              for c in pr.get("statusCheckRollup") or []}
    if checks.get("factory-gate") != "SUCCESS" or checks.get("factory-human-approval") == "SUCCESS":
        return False
    updated = datetime.fromisoformat(pr["updatedAt"].replace("Z", "+00:00"))
    return (now - updated).total_seconds() > hours * 3600


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile")
    args = ap.parse_args()
    prof = active_profile(load_config(), args.profile)
    if prof.get("human_review") == "off":
        print("Profil ohne menschliche Freigabe – keine Eskalation.")
        return
    hours = int(prof.get("escalation_after_hours", 24))
    prs = json.loads(gh("pr", "list", "--state", "open", "--json", "number,updatedAt,statusCheckRollup"))
    now = datetime.now(timezone.utc)
    for pr in prs:
        if needs_escalation(pr, hours, now):
            who = prof.get("escalate_to") or "Vertretung"
            body = (f"{MARK}\n⏰ Dieser Pull Request wartet seit über {hours} h auf die menschliche Freigabe. "
                    f"Bitte übernehmen: {who}. Eine automatische Freigabe gibt es nicht.")
            gh("pr", "comment", str(pr["number"]), "--body", body)
            print(f"Eskaliert: #{pr['number']}")


if __name__ == "__main__":
    main()
