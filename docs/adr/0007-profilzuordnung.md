# ADR-0007 · Lokale Profile für Repositories und GitHub-Organisationen

> [Current release](0023-skills-only.md) · Use the matching app and profile. A path or argument cannot switch profiles.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  target[Ziel des Pull Requests ermitteln] --> lookup[Lokale Regeln für Repository und Organisation lesen]
  lookup --> result{Passende Profile}
  result -->|Keines| ask[Profil und Geltungsbereich erfragen]
  ask --> save[Zuordnung lokal speichern]
  save --> lookup
  result -->|Eindeutig| use[Profil für den Auftrag verwenden]
  result -->|Widerspruch| conflict[Anhalten und beide Zuordnungen anzeigen]
  conflict --> askConflict{Welches Profil soll gelten?}
  askConflict -->|Ausdrückliche Auswahl| use
  askConflict -->|Keine Antwort| stop[Auftrag bleibt angehalten]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-5 und LF-6](../plan/offene-fragen.yaml).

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
| Repository `github.com/alex/demo` → `themattcode` | `alex/demo` | themattcode mit Claude |
| Organisation `github.com/beispiel-gmbh` → `itdesign` | `beispiel-gmbh/demo` | itdesign mit Codex und Pflichtfreigabe |
| Keine passende Regel | `anderes-team/demo` | Vor dem ersten Modellaufruf nachfragen |
| Organisation `beispiel-gmbh` → `itdesign`, Repository `beispiel-gmbh/demo` → `themattcode` | `beispiel-gmbh/demo` | Beide Regeln anzeigen und anhalten |

Die Namen sind Beispiele. Für unbekannte Projekte darf die CLI das heutige
Standardprofil `themattcode` aus `factory/profiles.yaml` nicht still übernehmen.
Bei mehreren passenden Regeln mit demselben Profil ist das Ergebnis eindeutig.

## Widersprüchliche Zuordnungen

Bei unterschiedlichen Profilen hat keine Regel automatisch Vorrang. Die CLI
zeigt das Zielrepository und beide Zuordnungen an und fragt, welches Profil
für den Auftrag gelten soll. Bis zur ausdrücklichen Auswahl startet die Factory
keinen Modellaufruf, ändert keine Projektdateien und führt weder Push noch
PR-Erstellung aus. Das gilt auch, wenn keine interaktive Rückfrage möglich ist.
Die Auswahl für den Auftrag allein ändert keine gespeicherte Regel.
