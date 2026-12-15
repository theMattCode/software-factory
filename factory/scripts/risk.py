"""Bestimmt Risiko-Tags, Prüftiefe, Stufe (plan/code) und ob ein menschliches Review nötig ist."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import active_profile, changed_files, load_config, match_any, write_github_output


def classify(files: list[str], cfg: dict, profile: dict, labels: list[str] | None = None) -> dict:
    labels = labels or []
    tags: set[str] = set()
    untagged = []
    for f in files:
        hit = False
        for rule in cfg.get("risk_rules", []):
            if match_any(f, rule["paths"]):
                tags.add(rule["tag"])
                hit = True
        if not hit:
            untagged.append(f)

    depth_cfg = profile.get("review_depth", {})
    full, light = set(depth_cfg.get("full", [])), set(depth_cfg.get("light", []))
    if tags & full:
        depth = "full"
    elif files and not untagged and tags and tags <= light:
        depth = "light"
    else:
        depth = "standard"

    plan_only = bool(files) and all(f.startswith("docs/") for f in files)
    stage = "plan" if plan_only else "code"

    reasons = []
    mode = profile.get("human_review", "off")
    if mode == "required":
        human = True
        reasons.append("Profil verlangt immer eine menschliche Freigabe")
    elif mode == "opt-in":
        triggers = sorted(tags & set(cfg.get("mandatory_human_review", [])))
        human = "factory:human-review" in labels or bool(triggers)
        if "factory:human-review" in labels:
            reasons.append("Opt-in per Label")
        if triggers:
            reasons.append("Pflicht-Trigger: " + ", ".join(triggers))
    else:
        human = False

    return {
        "profile": profile["name"],
        "engine": profile.get("engine", "claude"),
        "stage": stage,
        "tags": sorted(tags),
        "depth": depth,
        "human_review": human,
        "human_review_reasons": reasons,
        "changed_files": files,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--profile")
    ap.add_argument("--labels", default="", help="Kommagetrennte PR-Labels")
    ap.add_argument("--out", required=True)
    ap.add_argument("--github-output")
    args = ap.parse_args()

    cfg = load_config()
    prof = active_profile(cfg, args.profile)
    files = changed_files(args.base, args.head)
    risk = classify(files, cfg, prof, [l for l in args.labels.split(",") if l])

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(risk, indent=2, ensure_ascii=False), encoding="utf-8")
    write_github_output(args.github_output, {
        "profile": risk["profile"], "engine": risk["engine"], "stage": risk["stage"],
        "depth": risk["depth"], "human_review": str(risk["human_review"]).lower(),
    })
    print(f"Profil={risk['profile']} Engine={risk['engine']} Stufe={risk['stage']} "
          f"Tiefe={risk['depth']} Mensch={risk['human_review']} Tags={risk['tags']}")


if __name__ == "__main__":
    main()
