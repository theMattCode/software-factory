# ADR-0005 · Lokale Prüfunterlagen und Zusammenfassung im Ziel-PR

```mermaid
flowchart LR
  subgraph local [Rechner des Entwicklers]
    run[Factory-Lauf] --> files[Lokale Dateien je Projekt und Lauf]
    run --> gate{Lokales Gate}
    gate -->|grün| summary[Commit-ID und drei Review-Ergebnisse]
    gate -->|rot| stop[Kein Push und kein PR]
  end
  subgraph target [GitHub-Zielrepository]
    summary --> body[PR-Beschreibung]
  end
```

Am 16.12.2026 vom Auftraggeber entschieden. [LF-2 und LF-3](../plan/offene-fragen.yaml)
ergänzen [ADR-0004](0004-lokale-factory.md).

## Lokale Ablage

Die Factory bewahrt Planung, Prompts, Rohprotokolle, einzelne Review-Ergebnisse,
Gate-Entscheidung und vollständiges Dossier als lokale Dateien auf. Die Ablage
liegt außerhalb des Factory- und des Zielrepositories. Auch fehlgeschlagene Läufe
bleiben nachvollziehbar. Neue Läufe überschreiben keine früheren Ergebnisse.

Als Beispiel für die Ablage dient
`~/.software-factory/projects/<projekt-id>/runs/<lauf-id>/`.
Gleichnamige Repositories unterschiedlicher Eigentümer müssen getrennt bleiben.
Die Factory legt keine Prüfunterlagen in Git ab und richtet keine Datenbank,
Synchronisation oder automatische Sicherung ein. Bei Verlust der lokalen Dateien
lässt sich das Dossier aus dem PR allein nicht wiederherstellen.

## Sichtbarkeit im Zielprojekt

Die Factory ergänzt die fachliche PR-Beschreibung um die vollständige geprüfte
Commit-ID und je ein Ergebnis für Architektur, Security und Qualität. Sie erzeugt
diesen Abschnitt aus den geprüften strukturierten Feldern. Freitext der Reviewer,
Befunde, Quelltextauszüge, lokale Pfade und Protokolle bleiben außerhalb des
Abschnitts. Der Abschnitt ist PR-Metadaten und erzeugt keinen Commit.

Die Aussage gilt nur für den genannten Commit. Sie ersetzt weder die menschliche
Freigabe im Profil `itdesign` noch die vorhandenen Prüfungen des Zielprojekts.
