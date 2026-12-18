# ADR-0006 · Eine lokale CLI für Terminal, Codex und Claude

> [Current release](0023-skills-only.md) · Skills are the only entry points. Drop the public CLI.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart LR
  terminal[Authentischer lokaler Start] --> cli[Factory-Steuerung]
  app[Passender Chat] -->|Skill mit App-Kontext| cli
  cli --> target[Ziel, Profil und Wirkung prüfen]
  target -->|Unklar oder fremd| blocked[Geschützten Zugriff ablehnen]
  target -->|Passender Skill oder lokaler Nutzer| run[Planung, Umsetzung und getrennte Reviews]
  run --> files[Lokale Prüfunterlagen]
  run --> gate{Lokales Gate}
  gate -->|grün| pr[PR im Zielrepository]
  gate -->|rot| stop[Kein Push und kein PR]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-4](../plan/offene-fragen.yaml).

## Zuständigkeiten

Nach [LF-29 A](0021-aktionsfreigaben.md) startet der Nutzer im Terminal
oder über den passenden Skill in einem bestehenden Chat. Die lokale
Steuerung prüft den zugeordneten App-Kontext und zeigt ausschließlich
freigegebene Ergebnisse an. Ein Aufruf ohne bestätigten Kontext kann
die technische Version lesen, aber keine geschützte Aktion auslösen.
Das Zielrepository braucht keine Skill-Dateien.

Die CLI prüft das Ziel und steuert den gemeinsamen Ablauf aus
[ADR-0004](0004-lokale-factory.md). Die Skills treffen keine eigenen
Gate-Entscheidungen und führen keinen separaten Push oder PR-Aufruf aus.
Für die Ablage und die PR-Zusammenfassung gilt
[ADR-0005](0005-lokale-pruefergebnisse.md).

Die vorhandenen Rollen für Planung, Testdesign, Implementierung und Reviews
behalten ihre getrennten Sessions. Der aufrufende Skill übernimmt keine
Reviewer-Rolle. Das gewählte Profil bestimmt weiterhin die Review-Engine und
die menschliche Freigabe. Die Zuordnung zum Zielprojekt beschreibt
[ADR-0007](0007-profilzuordnung.md).

Der Zugriffspfad nach [LF-27](0019-vermittler.md) ist Voraussetzung.
Pro Profil gilt die Gleichheit der Ergebnisse nur für zugelassene Einstiege.
Der profilfremde Skill darf keinen Auftrag starten.

## Abnahme

Bei gleichem Auftrag, Ziel, Profil und Prüfstand müssen das Terminal und der jeweils zugelassene Skill
dieselben Prüfschritte anfordern. Bei einem fehlenden Review-Ergebnis darf
keiner der Einstiege einen Branch hochladen oder einen PR anlegen. Die
CI-Konfiguration des Zielprojekts bleibt in allen Fällen unverändert.
