# Software Factory

Fließband für KI-gestützte Entwicklung mit getrennten Architektur-, Security- und Qualitätsreviews. Ein Kern, zwei Profile: **themattcode** mit Claude, **itdesign** mit Codex.

## Lokale Factory in Entwicklung

Die [Aufgaben des Piloten](docs/plan/5-tasks.md) beschreiben den Umbau.
Die lokale Factory soll Zielprojekte ohne Änderung ihrer CI bearbeiten.
Die technische [Versionsabfrage](docs/adr/0020-json.md) lässt sich aus
dem Factory-Verzeichnis ausführen.

```bash
python3 -I factory/scripts/factory_cli.py --version
```

Die Ausgabe `{"version":1}` bestätigt ausschließlich die Schnittstellenversion.
Die Abfrage liest keinen Auftrag. Für geschützte Aufträge gelten die
[nativen App-Berechtigungen](docs/adr/0019-vermittler.md). Codex ist an
`itdesign` gebunden, Claude an `themattcode`. Der Nutzer startet die
lokale Steuerung unabhängig von der App. Ohne nachgewiesene Sitzung und
wirksame Beschränkungen bleiben fachliche Aufrufe gesperrt. Eine eigene
Sandbox, ein zusätzlicher Dienstnutzer und eine VM entfallen.

`make test` prüft die internen Bausteine mit synthetischen Daten.
Unter macOS lässt sich mit installierter Codex CLI zusätzlich die
Dateitrennung und die Netzsperre der nativen Sandbox für Shell und Kindprozess testen.

```bash
python3 -B factory/tests/native_codex_probe.py
```

Der Test verwendet ein temporäres Berechtigungsprofil und Testdateien.
Er prüft den Lesezugriff auch über Git ohne Filter oder Schreibzugriffe.
Dafür benötigt er Git aus den Apple Command Line Tools unter
`/Library/Developer/CommandLineTools/usr/bin/git`.
Ein Perl-Client prüft die Netzsperre ohne Freigabe ausschließlich gegen
einen lokalen Listener auf `127.0.0.1`. Vor und nach dem Test prüft derselbe
Client außerhalb der Sandbox die Erreichbarkeit. Der Test ändert keine
App-Einstellungen und gibt keinen produktiven Zugriff frei.
Die [Abnahme pro App](docs/plan/4-tests.md) erfordert zusätzlich den
Nachweis für die tatsächliche Sitzung, alle Werkzeuge und gezielte Netzfreigaben.

## Bestehendes Template für die Factory selbst

```mermaid
flowchart TB
  intake[Intake] --> plan[Planung in 5 Ebenen]
  plan --> refine{Unklar?}
  refine -->|ja| fragen[Refinement: offene Fragen mit Optionen]
  fragen --> plan
  refine -->|nein| planrev[Plan-Reviews x3]
  planrev --> impl[Implementierung]
  impl --> checks[CI-Checks deterministisch]
  checks --> rev[Code-Reviews x3, getrennte Sessions]
  rev --> dossier[Review-Dossier: Vorher/Nachher]
  dossier --> human{Profil}
  human -->|themattcode| gate[Release-Gate]
  human -->|itdesign| approve[Pflicht-Freigabe mit Geprüft-Zeile]
  approve --> gate
  gate --> betrieb[Betrieb]
  betrieb -.->|Befunde zurück an die Ebene| plan
```

## Aufbau

```mermaid
flowchart LR
  subgraph kern [factory/ - Quelle der Wahrheit]
    std[standards/]
    roles[roles/]
    schemas[schemas/]
    prof[profiles.yaml]
    scripts[scripts/]
  end
  roles --> sync[make sync]
  sync --> claude[CLAUDE.md + .claude/agents/]
  sync --> codex[AGENTS.md + .agents/skills/]
  scripts --> ci[.github/workflows/]
```

| Ordner/Datei | Inhalt |
|---|---|
| `factory/profiles.yaml` | Profile `themattcode`/`itdesign`, Risiko-Regeln, Diff-Arten |
| `factory/standards/` | Regeln je Review (A1–A8, S1–S9, Q1–Q7), Planung, Schaubilder |
| `factory/roles/` | Rollen: planner, test-designer, implementer, 3 Reviewer |
| `factory/schemas/` | JSON-Schema für Review-Ergebnisse |
| `factory/scripts/` | Risiko, Prompt, Ergebnisprüfung, Gate, Mermaid-Diff, Dossier, Freigabe, Eskalation |
| `docs/plan/` | Die 5 Planungsebenen + `offene-fragen.yaml` |
| `docs/adr/` | Architekturentscheidungen |
| `docs/risikoakzeptanzen.yaml` | Bewusst akzeptierte Befunde mit Begründung |
| `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.agents/` | **Generiert** – nicht von Hand ändern |

## Schnellstart (themattcode, lokal)

```bash
make setup                      # Abhängigkeiten + Adapter
claude                          # Planung mit dem Subagent "planner"
make check-plan                 # Definition of Ready prüfen
# ... implementieren, committen ...
make review BASE=main           # Checks, 3 Reviews, Gate, Dossier
open .factory/work/dossier.md
make demo                       # Beispiel-Dossier ohne Agenten ansehen
```

[SETUP.md](SETUP.md) beschreibt die Einrichtung der CI und des Profils `itdesign`.

## Prinzipien

1. **Wer erzeugt, prüft nicht.** Jede Rolle läuft in einer eigenen Session. Reviewer sehen keine PR-Beschreibung und keinen Autor-Verlauf.
2. **Erst Maschinen, dann Urteil.** KI-Reviews starten nur, wenn die deterministischen Checks grün sind.
3. **Fail-closed.** Fehlt eine Reviewer-Ausgabe oder ist sie ungültig, entsteht ein Blocker.
4. **Auch Grün wird begründet.** Jedes Ergebnis enthält den Prüfumfang.
5. **Schaubild zuerst.** Planung in Mermaid; das Dossier zeigt Vorher/Nachher farbig.
6. **Kein Timeout gibt frei.** Wartende Freigaben werden eskaliert, nie automatisch erteilt.
