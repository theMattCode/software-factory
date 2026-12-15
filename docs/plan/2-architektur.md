---
ebene: 2
status: entwurf
---
```mermaid
flowchart LR
  build[dossier.py] -->|dossier-kommentar.md| artifact[(Dossier-Artefakt)]
  artifact -.->|Veröffentlichung gemäß T1-F2| publish[Python-Skript]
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

Der bisherige Job führt Code aus dem Pull Request aus. Er darf kein Schreibrecht
für PR-Kommentare erhalten. Die konkrete Trennung ist unter [T1-F2](offene-fragen.yaml)
offen. Bis zur Klärung bleibt die Umsetzung blockiert.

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
