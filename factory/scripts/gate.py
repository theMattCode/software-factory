"""Maschinelles Release-Gate: wertet Review-Ergebnisse gegen das Profil aus.

Die menschliche Freigabe ist ein eigener Check (check_approval.py).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import active_profile, load_acceptances, load_config, load_results


def evaluate(results: dict, profile: dict, reviewers: list[str], acceptances: list[dict],
             checks_ok: bool = True) -> dict:
    accepted = {a["finding_id"]: a for a in acceptances}
    blocking, accepted_hits, problems = [], [], []
    blocker_override = False

    if not checks_ok:
        problems.append("Deterministische Checks sind rot")

    for r in reviewers:
        res = results.get(r)
        if res is None:
            problems.append(f"Ergebnis von Reviewer '{r}' fehlt")
            continue
        if res.get("invalid"):
            problems.append(f"Ausgabe von Reviewer '{r}' ist ungültig")
        for f in res.get("findings", []):
            if f["severity"] not in profile["block_on"]:
                continue
            if f["id"] in accepted and not res.get("invalid"):
                if f["severity"] == "blocker":
                    if not profile.get("allow_blocker_override", False):
                        blocking.append({**f, "reviewer": r, "note": "Blocker-Akzeptanz im Profil nicht erlaubt"})
                        continue
                    blocker_override = True
                accepted_hits.append({**f, "reviewer": r, "acceptance": accepted[f["id"]]})
            else:
                blocking.append({**f, "reviewer": r})

    status = "pass" if not blocking and not problems else "fail"
    return {
        "status": status,
        "profile": profile["name"],
        "problems": problems,
        "blocking": blocking,
        "accepted": accepted_hits,
        "blocker_override": blocker_override,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--profile")
    ap.add_argument("--acceptances")
    ap.add_argument("--checks-status", default="success", help="Ergebnis des Checks-Jobs")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    cfg = load_config()
    prof = active_profile(cfg, args.profile)
    gate = evaluate(load_results(args.results), prof, cfg["reviewers"],
                    load_acceptances(args.acceptances), args.checks_status == "success")

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(gate, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(f"Gate: {gate['status'].upper()}")
    for p in gate["problems"]:
        print(f"  - {p}")
    for b in gate["blocking"]:
        print(f"  - [{b['severity']}] {b['id']}: {b['title']}")
    sys.exit(0 if gate["status"] == "pass" else 1)


if __name__ == "__main__":
    main()
