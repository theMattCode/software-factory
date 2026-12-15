#!/usr/bin/env bash
# Lokales Fließband ohne CI: Checks -> 3 getrennte Reviews -> Gate -> Dossier.
# Aufruf: local_review.sh [BASE=main] [HEAD=HEAD]   (nur committete Änderungen werden geprüft)
set -uo pipefail
BASE="${1:-main}"
HEAD="${2:-HEAD}"
cd "$(dirname "$0")/../.." || exit 1
W=.factory/work
R=.factory/results
rm -rf "$R"; mkdir -p "$W" "$R"

python3 factory/scripts/risk.py --base "$BASE" --head "$HEAD" --out "$W/risk.json" || exit 1
get() { python3 -c "import json;print(json.load(open('$W/risk.json'))['$1'])"; }
ENGINE=$(get engine); STAGE=$(get stage); DEPTH=$(get depth)

FACTORY_STAGE="$STAGE" bash factory/scripts/checks.sh "$BASE" "$HEAD"
CHECKS=$([ $? -eq 0 ] && echo success || echo failure)

if [ "$CHECKS" = "success" ]; then
  for r in architecture security quality; do
    echo "== Review: $r ($ENGINE, eigene Session) =="
    python3 factory/scripts/build_prompt.py --reviewer "$r" --stage "$STAGE" --depth "$DEPTH" \
      --base "$BASE" --head "$HEAD" --out "$W/prompt-$r.md"
    bash factory/scripts/run_agent.sh "$ENGINE" "$W/prompt-$r.md" "$W/raw-$r.md" || true
    python3 factory/scripts/extract_result.py --reviewer "$r" --stage "$STAGE" --engine "$ENGINE" \
      --raw "$W/raw-$r.md" --out "$R/$r.json"
  done
else
  echo "Checks rot: KI-Reviews übersprungen."
fi

python3 factory/scripts/gate.py --results "$R" --checks-status "$CHECKS" --out "$W/gate.json"
GATE=$?
python3 factory/scripts/dossier.py --results "$R" --gate "$W/gate.json" --risk "$W/risk.json" \
  --base "$BASE" --head "$HEAD" --checks-status "$CHECKS" --checks-report "$W/checks.md" --out "$W/dossier.md"
echo "Dossier: $W/dossier.md"
exit "$GATE"
