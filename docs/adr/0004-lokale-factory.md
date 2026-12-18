# ADR-0004 · Lokale Factory für bestehende GitHub-Projekte

> [Current release](0023-skills-only.md) · Run locally through the app. Existing target CI remains unchanged.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart LR
  subgraph local [Rechner des Entwicklers]
    rules[Factory mit Rollen und Standards] --> run[Lokale Factory-CLI]
    target[Ziel-Checkout] -->|Basis und geprüfter Commit| run
    run --> workspace[Branch und Arbeitsverzeichnis je Auftrag]
    workspace --> plan[Planung]
    plan --> design[Getrenntes Testdesign]
    design --> planreviews[Drei Planreviews]
    planreviews -->|Plan bereit und geprüft| impl[Umsetzung im Zielprojekt]
    impl --> checks[Lokale Checks]
    checks --> review[Drei getrennte Code-Reviews]
    review --> gate[Dossier und lokales Gate]
    gate -->|grün| preview[Vorschau vor erstem Push bestätigen]
    preview -->|Bestätigt| publish[Geprüften Stand veröffentlichen]
    gate -->|rot| stop[Kein Push und kein PR]
  end
  subgraph remote [GitHub des Zielprojekts]
    publish --> branch[Zielbranch für die Änderung]
    branch --> pr[Pull Request mit Review-Zusammenfassung]
    branch -->|Push| ci[Bestehende CI und Reviewregeln]
    pr --> ci
  end
  subgraph factory [GitHub der Factory]
    own[Änderung an der Factory] --> ownci[Eigene CI der Factory]
  end
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-1](../plan/offene-fragen.yaml).

## Entscheidung

Die Factory läuft lokal und bearbeitet bestehende GitHub-Repositories. Sie führt
die Reviews selbst durch und eröffnet den PR im jeweiligen Zielrepository.
Die CI der Factory prüft ausschließlich Änderungen an der Factory selbst.

Ein Zielprojekt benötigt weder ein Factory-Template noch zusätzliche Workflows,
Secrets, Statuschecks, Hooks oder Änderungen an Branch-Regeln. Die Factory
überträgt keine Projektänderungen oder Prüfunterlagen an ihr eigenes GitHub-Repo.
Die vorhandene Ziel-CI reagiert auf Push und PR nach ihren eigenen Regeln.

## Bestehende Ziel-CI

Am 17.12.2026 mit [LF-22](../plan/offene-fragen.yaml) präzisiert.
Die Factory verwendet die regulären Rechte des bestätigten GitHub-Kontos.
Weder beim ersten Push noch bei der Nacharbeit verlangt sie einen Nachweis
über die Eignung der Ziel-CI. Das gilt auch bei geänderten Workflows.
Bereits ein Push kann die im Zielprojekt vorgesehenen Aktionen auslösen.

Die lokalen Prüfungen und die [Bestätigung vor dem ersten Push](0014-veroeffentlichung.md)
bleiben erforderlich. Lehnt das Zielrepository einen Schreibzugriff ab,
meldet die Factory das Ergebnis und umgeht die Regel nicht.

## Konsequenzen

- Die Installation liefert Rollen, Standards und Werkzeuge. Git-Diff, Basis,
  Head und Branch gehören zum gewählten Zielprojekt. [ADR-0008](0008-arbeitsverzeichnis.md)
  regelt die Wahl des Arbeitsverzeichnisses bei parallelen Aufträgen.
  Laufdaten müssen je Projekt
  und Durchlauf getrennt bleiben. [ADR-0005](0005-lokale-pruefergebnisse.md)
  regelt Ablage und Veröffentlichung. Eine frühere Prüfung darf keinen anderen
  Stand oder ein anderes Repository freigeben.
- Der lokale Prozess bindet das Ergebnis an Zielrepository, Basis und geprüften
  Head. Vor der Veröffentlichung prüft er diese Zuordnung erneut. Bei Abweichung
  oder fehlender gültiger Review-Ausgabe stoppt er vor dem Schreiben.
- Architektur, Security und Qualität prüfen Plan und Code jeweils unabhängig.
  Dossier und Rohprotokolle bleiben erhalten. Lokal gestartete Claude- und
  Codex-Sessions können weiterhin die jeweiligen Modelldienste verwenden.
- Im Profil `itdesign` bleibt die menschliche Freigabe mit `Geprüft:` für den
  aktuellen Commit Pflicht. Ein PR ist keine Freigabe. Ohne Eingriff in die
  Zielregeln kann die Factory nur ihre eigenen Aktionen sperren. Sie kann
  manuelle Merges auf GitHub nicht allgemein verhindern.
- Der bisherige T1-Entwurf zur Veröffentlichung per GitHub Actions ist keine
  Voraussetzung für das lokale Verfahren. Sein weiterer Einsatz im Factory-Repo
  wird separat entschieden.

## Umsetzung

[ADR-0006](0006-cli-und-skills.md) beschreibt den direkten Aufruf und die
Skills für Codex und Claude. Der bisherige lokale Einstieg wechselt ins
Factory-Verzeichnis. Die Git-Helfer
verwenden dasselbe Verzeichnis als Standard. Der Umbau beginnt damit, diese
Kopplung zu lösen. Für die spätere Abnahme sollen zwei unabhängige Test-Repos
mit gleichnamigen Branches nachweisen, dass nur das gewählte Ziel beschrieben
wird und beide CI-Konfigurationen bytegleich bleiben.
