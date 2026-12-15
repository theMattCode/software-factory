#!/usr/bin/env bash
# Deterministische Checks. Laufen vor jedem KI-Review ("erst Maschinen, dann Urteil").
# Aufruf: checks.sh <BASE> [HEAD]     Bericht: .factory/work/checks.md
set -uo pipefail
BASE="${1:?BASE fehlt}"
HEAD="${2:-HEAD}"
STAGE="${FACTORY_STAGE:-code}"
cd "$(dirname "$0")/../.." || exit 1
mkdir -p .factory/work
REPORT=.factory/work/checks.md
fail=0

echo "# Deterministische Checks (Stufe $STAGE)" > "$REPORT"

run() {
  local name="$1"; shift
  printf '\n## %s\n\n```\n' "$name" >> "$REPORT"
  if "$@" >> "$REPORT" 2>&1; then st="✅"; else st="❌"; fail=1; fi
  printf '```\n\nErgebnis: %s\n' "$st" >> "$REPORT"
  echo "$st $name"
}

skip() {
  printf '\n## %s\n\n⚠️ übersprungen: %s\n' "$1" "$2" >> "$REPORT"
  echo "⚠️ $1 übersprungen ($2)"
}

osv() {
  osv-scanner scan source --recursive .
  local rc=$?
  [ "$rc" -eq 128 ] && { echo "Keine Paketquellen gefunden."; return 0; }
  return "$rc"
}

run "Adapter synchron" python3 factory/scripts/sync_adapters.py --check
run "Planung (Definition of Ready)" python3 factory/scripts/check_plan.py --stage "$STAGE"

if command -v gitleaks >/dev/null 2>&1; then
  run "Secrets (gitleaks)" gitleaks git --no-banner --redact --log-opts="$BASE..$HEAD" .
else
  skip "Secrets (gitleaks)" "gitleaks nicht installiert"
fi

if [ "$STAGE" = "code" ]; then
  if command -v semgrep >/dev/null 2>&1; then
    run "SAST (semgrep)" semgrep scan --config p/default --metrics off --error --baseline-commit "$BASE" --quiet
  else
    skip "SAST (semgrep)" "semgrep nicht installiert"
  fi
  if command -v osv-scanner >/dev/null 2>&1; then
    run "Abhängigkeiten (osv-scanner)" osv
  else
    skip "Abhängigkeiten (osv-scanner)" "osv-scanner nicht installiert"
  fi
  if [ -x factory/project-checks.sh ]; then
    run "Projekt-Checks (Tests, Architekturregeln, Linter)" factory/project-checks.sh "$BASE" "$HEAD"
  else
    skip "Projekt-Checks" "factory/project-checks.sh fehlt oder ist nicht ausführbar"
  fi
fi

echo
[ "$fail" -eq 0 ] && echo "Deterministische Checks: GRÜN" || echo "Deterministische Checks: ROT (Details: $REPORT)"
exit "$fail"
