"""Remind the backup reviewer when human approval is overdue. Never approve automatically."""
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
        print("No escalation required for this profile.")
        return
    hours = int(prof.get("escalation_after_hours", 24))
    prs = json.loads(gh("pr", "list", "--state", "open", "--json", "number,updatedAt,statusCheckRollup"))
    now = datetime.now(timezone.utc)
    for pr in prs:
        if needs_escalation(pr, hours, now):
            who = prof.get("escalate_to") or "backup reviewer"
            body = (f"{MARK}\n⏰ This pull request has been awaiting human approval for more than {hours} hours. "
                    f"{who}, please review it. Approval is never automatic.")
            gh("pr", "comment", str(pr["number"]), "--body", body)
            print(f"Escalated: #{pr['number']}")


if __name__ == "__main__":
    main()
