---
ebene: 2
status: ready
---
```mermaid
flowchart LR
  build[dossier.py] -->|dossier-kommentar.md| artifact[(Dossier-Artefakt)]
  artifact -->|workflow_run| publish[Python-Skript]
  publish -->|JSON über stdin| gh[gh api]
  gh -->|HTTPS| api[GitHub REST API]
```

```mermaid
flowchart LR
  subgraph external [Nicht vertrauenswürdig]
    body[PR-Kommentare]
    pr[PR-Code] --> text[Dossiertext]
  end
  subgraph trusted [Veröffentlichung ohne PR-Code]
    select[Auswahl nach Autor und Marker]
    write[Schreiben im aktuellen PR]
    select -->|null oder ein Treffer| write
    select -->|mehrere Treffer| stop[Fehler ohne Schreibzugriff]
  end
  body -->|nur Daten| select
  text -->|nur als JSON-Feld| write
  token[Job-Token] -->|GH_TOKEN| write
```

# T1 · Veröffentlichung


Der Job liest alle Seiten von `repos/{owner}/{repo}/issues/{pr}/comments`.
Zum Anlegen dient POST auf dieselbe Ressource, zum Ändern PATCH auf
`repos/{owner}/{repo}/issues/comments/{id}`. Repository und PR stammen aus dem
Workflow-Kontext. Schreibvorgänge pro PR werden serialisiert.

Keine Shell-Auswertung von Text, keine Token im Log. Pro Lauf höchstens ein
Schreibversuch. API-Fehler beenden den Schritt mit einer Fehlermeldung.
Bei Erfolg protokolliert der Schritt Methode, PR-Nummer und Kommentar-ID ohne Kommentartext oder Zugangsdaten.
Der vorhandene Artefakt-Upload mit `always()` bleibt erhalten.

[ADR-0002](../adr/0002-dossier-kommentar.md) legt die Auswahl fest.
Der vom API-Feld `user.login` gelieferte Autor muss `github-actions[bot]` sein.
Die erste Zeile muss ohne weitere Zeichen dem Marker entsprechen. Die Prüfung
identifiziert den Bot, einzelne Workflows desselben Bots kann sie nicht unterscheiden.

## Trennung gemäß [ADR-0003](../adr/0003-veroeffentlichung.md)

Der PR-Job lädt nur den Kommentar separat als `dossier-comment-${{ github.run_attempt }}`
mit einer Datei `dossier-kommentar.md` hoch. Bestehende Dossier-Artefakte bleiben erhalten.
`factory-publish.yml` reagiert auf `workflow_run.completed` von `factory`.
Nur der Publisher benötigt `actions: read`, `contents: read` und `pull-requests: write`.
Checkout des Standardbranch-Commits (github.sha) ohne gespeicherte Zugangsdaten,
Action per Commit fixiert. Keine Installation oder Caches. Nur Python-Standardbibliothek
und gh. Nur der Skriptschritt erhält GH_TOKEN, keine weiteren Secrets.

`python3 -I factory/scripts/publish_dossier.py` liest GITHUB_EVENT_PATH und
GITHUB_REPOSITORY. Quelle prüfen (Pfad .github/workflows/factory.yml, Ereignis
pull_request, success oder failure, gleiches Head-Repository). Nie PR-Nummer,
Repository, URL oder Code aus dem Artefakt übernehmen. PR-Nummer aus genau einem
Eintrag in workflow_run.pull_requests. Unmittelbar vor POST/PATCH offenen PR,
Head-Repository und Head-SHA gegen workflow_run.head_sha per GET prüfen.
Bei fehlender Zuordnung, Fork oder Abweichung keine Veröffentlichung.

Nur Artefakte der auslösenden Run-ID über gh api lesen. Genau ein nicht abgelaufener
Treffer für diesen Versuch. ZIP im Speicher lesen, keine Extraktion auf Platte.
Maximal 1 MiB Archiv und 256 KiB Text, nur die eine erwartete reguläre Datei,
UTF-8, gültiger Marker, maximal 65.536 Zeichen. Keine Ausgabe fremder Daten,
auch nicht über stderr. Begrenzte Laufzeit und keine eigenen Schreibwiederholungen.
Der Kommentar ist für PR-Leser bestimmt. Rohprotokolle der Agenten bleiben separat.
Der vollständige Checkbericht bleibt im Dossier-Artefakt und entfällt im PR-Kommentar.
Beim ZIP-Download vorab die von GitHub gemeldete Größe prüfen. Ausschließlich
GitHub-Endpunkte aus festem Repository und validierten numerischen IDs aufrufen.
