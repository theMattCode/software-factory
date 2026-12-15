#!/usr/bin/env bash
# Führt einen Reviewer-Agenten nur lesend aus.
# Aufruf: run_agent.sh <claude|codex> <prompt-datei> <ausgabe-datei>
# Der Prompt liegt als Datei vor; der Agent bekommt nur den Verweis darauf.
set -euo pipefail
ENGINE="$1"; PROMPT="$2"; OUT="$3"
TASK="Lies die Aufgabe in der Datei ${PROMPT} und führe sie exakt aus. Ändere keine Dateien."

case "$ENGINE" in
  claude)
    claude -p "$TASK" --allowedTools "Read,Grep,Glob" > "$OUT"
    ;;
  codex)
    codex exec --sandbox read-only "$TASK" > "$OUT"
    ;;
  *)
    echo "Unbekannte Engine: $ENGINE" >&2; exit 2
    ;;
esac
