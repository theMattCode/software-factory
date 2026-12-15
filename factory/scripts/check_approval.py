"""Menschliche Freigabe prüfen (eigener Status-Check `factory-human-approval`).

Gültig ist eine Freigabe nur, wenn sie
- von einer berechtigten Person (approvers) stammt,
- sich auf den aktuellen Commit bezieht,
- eine Zeile mit dem Marker (Standard "Geprüft:") und echtem Inhalt enthält.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

from common import active_profile, changed_files, load_config
from risk import classify


def evaluate_reviews(reviews: list[dict], head_sha: str, approvers: list[str], marker: str) -> tuple[bool, list[str]]:
    msgs = []
    if not approvers:
        return False, ["Keine Freigabeberechtigten konfiguriert (profiles.yaml: approvers)"]
    allowed = {a.lower() for a in approvers}
    latest: dict[str, dict] = {}
    for r in reviews:
        user = (r.get("user") or {}).get("login", "").lower()
        if r.get("state") in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            latest[user] = r

    marker_re = re.compile(rf"^\s*{re.escape(marker)}\s*(.{{10,}})$", re.M)
    ok = False
    for user, r in latest.items():
        if user not in allowed:
            continue
        if r["state"] == "CHANGES_REQUESTED":
            return False, [f"{user} hat Änderungen angefordert"]
        if r["state"] != "APPROVED":
            continue
        if r.get("commit_id") != head_sha:
            msgs.append(f"Freigabe von {user} bezieht sich auf einen älteren Commit")
            continue
        if not marker_re.search(r.get("body") or ""):
            msgs.append(f"Freigabe von {user} ohne Zeile '{marker} …' (mind. 10 Zeichen) – zählt nicht")
            continue
        ok = True
        msgs.append(f"Gültige Freigabe von {user}")
    if not ok and not msgs:
        msgs.append("Noch keine Freigabe einer berechtigten Person")
    return ok, msgs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--pr", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", required=True)
    ap.add_argument("--labels", default="")
    ap.add_argument("--profile")
    args = ap.parse_args()

    cfg = load_config()
    prof = active_profile(cfg, args.profile)
    risk = classify(changed_files(args.base, args.head), cfg, prof, [l for l in args.labels.split(",") if l])
    if not risk["human_review"]:
        print(f"Menschliche Freigabe im Profil '{prof['name']}' für diese Änderung nicht erforderlich.")
        sys.exit(0)

    raw = subprocess.run(["gh", "api", f"repos/{args.repo}/pulls/{args.pr}/reviews?per_page=100"],
                         capture_output=True, text=True, check=True).stdout
    ok, msgs = evaluate_reviews(json.loads(raw), args.head, prof.get("approvers", []),
                                prof.get("approval_marker", "Geprüft:"))
    print("Gründe für Pflicht-Freigabe: " + "; ".join(risk["human_review_reasons"]))
    for m in msgs:
        print(f"- {m}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
