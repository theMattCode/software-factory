# ADR-0007 · Lokale Profile für Repositories und GitHub-Organisationen

```mermaid
flowchart TD
  target[Ziel des Pull Requests ermitteln] --> lookup[Lokale Regeln für Repository und Organisation lesen]
  lookup --> result{Passende Profile}
  result -->|Keines| ask[Profil und Geltungsbereich erfragen]
  ask --> save[Zuordnung lokal speichern]
  save --> lookup
  result -->|Eindeutig| use[Profil für den Auftrag verwenden]
  result -->|Widerspruch| conflict[Offene Entscheidung LF-6]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-5](../plan/offene-fragen.yaml).

## Entscheidung

Die gemeinsame CLI ermittelt das Profil aus dem GitHub-Ziel des Pull Requests.
Eine Zuordnung gilt entweder für ein einzelnes Repository oder für die ausdrücklich
gewählte Organisation. Ein Profil für ein Repository gilt nur für dieses Projekt.
Nur eine Organisationsregel umfasst auch künftig hinzukommende Repositories.

Die Zuordnungen liegen lokal außerhalb der Git-Repositories. Terminal, Codex
und Claude verwenden dieselben Regeln. Ein Wechsel des lokalen Ordnernamens oder
zwischen SSH und HTTPS ändert die Zuordnung zum selben GitHub-Ziel nicht.

## Beispiele

| Lokale Regel | Ziel | Ergebnis |
|---|---|---|
| Repository `github.com/alex/demo` → `privat` | `alex/demo` | Privat mit Claude |
| Organisation `github.com/beispiel-gmbh` → `firma` | `beispiel-gmbh/demo` | Firma mit Codex und Pflichtfreigabe |
| Keine passende Regel | `anderes-team/demo` | Vor dem ersten Modellaufruf nachfragen |

Die Namen sind Beispiele. Für unbekannte Projekte darf die CLI das heutige
Standardprofil `privat` aus `factory/profiles.yaml` nicht still übernehmen.
Bei mehreren passenden Regeln mit demselben Profil ist das Ergebnis eindeutig.
Für unterschiedliche Profile bleibt [LF-6](../plan/offene-fragen.yaml) offen,
weil die Entscheidung sowohl den Modelldienst als auch die Freigabe betrifft.
