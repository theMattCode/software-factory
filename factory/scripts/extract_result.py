"""Validate review output. Missing or invalid results block the gate."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import jsonschema

from common import FACTORY

SCHEMA = json.loads((FACTORY / "schemas" / "review-result.schema.json").read_text(encoding="utf-8"))


def extract_json_block(text: str) -> dict:
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if not blocks:
        raise ValueError("No JSON code block in the output")
    return json.loads(blocks[-1])


def normalize(data: dict, reviewer: str, stage: str) -> dict:
    jsonschema.validate(data, SCHEMA)
    if data["reviewer"] != reviewer:
        raise ValueError(f"Expected reviewer {reviewer}, got {data['reviewer']}")
    data["stage"] = stage
    # Keep the verdict consistent with the findings
    if any(f["severity"] in ("blocker", "major") for f in data["findings"]):
        data["verdict"] = "fail"
    return data


def failed(reviewer: str, stage: str, reason: str) -> dict:
    return {
        "reviewer": reviewer,
        "stage": stage,
        "verdict": "fail",
        "invalid": True,
        "checked_scope": ["(no valid review output)"],
        "findings": [{
            "id": f"{reviewer}-ungueltig",
            "severity": "blocker",
            "rule": "F0",
            "title": "Missing or invalid review output",
            "evidence": reason[:800],
            "plan_level": "code",
        }],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reviewer", required=True)
    ap.add_argument("--stage", required=True)
    ap.add_argument("--engine", default="")
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    raw = Path(args.raw)
    try:
        text = raw.read_text(encoding="utf-8")
        result = normalize(extract_json_block(text), args.reviewer, args.stage)
    except FileNotFoundError:
        result = failed(args.reviewer, args.stage, f"Missing output file {raw}")
    except (ValueError, json.JSONDecodeError, jsonschema.ValidationError) as err:
        result = failed(args.reviewer, args.stage, str(err))

    result["engine"] = args.engine
    result["raw_log"] = str(raw)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    n = len(result["findings"])
    print(f"{args.reviewer}: {result['verdict']} ({n} findings){' [INVALID]' if result.get('invalid') else ''}")


if __name__ == "__main__":
    main()
