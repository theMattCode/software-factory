#!/usr/bin/env bash
# Run automated checks before reviews.
# Usage: checks.sh <BASE> [HEAD]     Report: .factory/work/checks.md
set -uo pipefail
BASE="${1:?Missing BASE}"
HEAD="${2:-HEAD}"
STAGE="${FACTORY_STAGE:-code}"
cd "$(dirname "$0")/../.." || exit 1
mkdir -p .factory/work
REPORT=.factory/work/checks.md
fail=0

echo "# Automated checks (stage $STAGE)" > "$REPORT"

run() {
  local name="$1"; shift
  printf '\n## %s\n\n```\n' "$name" >> "$REPORT"
  if "$@" >> "$REPORT" 2>&1; then st="✅"; else st="❌"; fail=1; fi
  printf '```\n\nResult: %s\n' "$st" >> "$REPORT"
  echo "$st $name"
}

skip() {
  printf '\n## %s\n\n⚠️ skipped: %s\n' "$1" "$2" >> "$REPORT"
  echo "⚠️ $1 skipped ($2)"
}

osv() {
  osv-scanner scan source --recursive .
  local rc=$?
  [ "$rc" -eq 128 ] && { echo "No package sources found."; return 0; }
  return "$rc"
}

run "Adapter consistency" python3 factory/scripts/sync_adapters.py --check
run "Plan readiness" python3 factory/scripts/check_plan.py --stage "$STAGE"

if command -v gitleaks >/dev/null 2>&1; then
  run "Secrets (gitleaks)" gitleaks git --no-banner --redact --log-opts="$BASE..$HEAD" .
else
  skip "Secrets (gitleaks)" "gitleaks not installed"
fi

if [ "$STAGE" = "code" ]; then
  if command -v semgrep >/dev/null 2>&1; then
    run "SAST (semgrep)" semgrep scan --config p/default --metrics off --error --baseline-commit "$BASE" --quiet
  else
    skip "SAST (semgrep)" "semgrep not installed"
  fi
  if command -v osv-scanner >/dev/null 2>&1; then
    run "Dependencies (osv-scanner)" osv
  else
    skip "Dependencies (osv-scanner)" "osv-scanner not installed"
  fi
  if [ -x factory/project-checks.sh ]; then
    run "Project checks (tests, architecture, lint)" factory/project-checks.sh "$BASE" "$HEAD"
  else
    skip "Project checks" "factory/project-checks.sh missing or not executable"
  fi
fi

echo
[ "$fail" -eq 0 ] && echo "Automated checks: PASSED" || echo "Automated checks: FAILED (details: $REPORT)"
exit "$fail"
