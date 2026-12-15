---
ebene: 2
status: ready
---
```mermaid
flowchart LR
  subgraph job [GitHub Actions - Job dossier]
    build[dossier.py] -->|dossier-kommentar.md| publish[Python-Skript]
    publish -->|JSON über stdin| gh[gh api]
  end
  gh -->|HTTPS| api[GitHub REST API]
```

```mermaid
flowchart LR
  subgraph external [Fremde Eingaben]
    body[PR-Kommentare und Dossiertext]
  end
  subgraph runner [Runner]
    select[Auswahl nach Autor und Marker]
    write[Schreiben im aktuellen PR]
  end
  body -->|nur Daten| select
  select -->|null oder ein Treffer| write
    select -->|mehrere Treffer| stop[Fehler ohne Schreibzugriff]
  token[Job-Token] -->|GH_TOKEN| write
```

# T1 · Veröffentlichung

Der Job liest alle Seiten von `repos/{owner}/{repo}/issues/{pr}/comments`.
Zum Anlegen dient POST auf dieselbe Ressource, zum Ändern PATCH auf
`repos/{owner}/{repo}/issues/comments/{id}`. Repository und PR stammen aus dem
Workflow-Kontext. Berechtigungen und Parallelitätsgruppe pro PR bleiben unverändert.

Keine Shell-Auswertung von Text, keine Token im Log. Pro Lauf höchstens ein
Schreibversuch. API-Fehler beenden den Schritt mit einer Fehlermeldung.
Der vorhandene Artefakt-Upload mit `always()` bleibt erhalten.

[ADR-0002](../../adr/0002-dossier-kommentar.md) legt die Auswahl fest.
Der vom API-Feld `user.login` gelieferte Autor muss `github-actions[bot]` sein.
Die erste Zeile muss ohne weitere Zeichen dem Marker entsprechen. Die Prüfung
identifiziert den Bot, einzelne Workflows desselben Bots kann sie nicht unterscheiden.
