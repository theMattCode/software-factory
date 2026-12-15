# ADR-0002 · Dossier-Kommentar eindeutig auswählen

```mermaid
flowchart LR
  filter[Bot und erste Zeile prüfen] --> count{Treffer im PR}
  count -->|0| create[Anlegen]
  count -->|1| update[Aktualisieren]
  count -->|mehrere| fail[Fehler ohne Schreibzugriff]
```

Der Auftraggeber hat am 15.12.2026 [T1-F1](../plan/t1/offene-fragen.yaml)
mit Option A entschieden. Nur Kommentare von `github-actions[bot]` mit
`<!-- factory-dossier -->` als exakter erster Zeile zählen.

Auch der neueste Treffer könnte das falsche Dossier sein. Bei mehreren
Treffern muss ein Mensch die doppelten Marker vor dem nächsten Lauf bereinigen.
Ältere Kommentare ohne Marker bleiben unverändert.
