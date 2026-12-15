#!/usr/bin/env bash
# Projektspezifische deterministische Checks. Hier eintragen, was zu deinem Stack passt.
# Exit-Code != 0 macht die Checks rot.
#
# Beispiele:
#   Tests:              make test | npm test | ./gradlew test | pytest
#   Architekturregeln:  ./gradlew test --tests '*ArchitectureTest'  (ArchUnit)
#                       npx depcruise src --config .dependency-cruiser.js
#   Mutation-Testing:   npx stryker run | pitest
#   Linter:             npm run lint | ruff check .
set -euo pipefail

if [ -f Makefile ] && grep -q '^test:' Makefile; then
  make test
else
  echo "Noch keine Projekt-Checks konfiguriert (factory/project-checks.sh anpassen)."
fi
