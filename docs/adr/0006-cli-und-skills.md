# ADR-0006 · Eine lokale CLI für Terminal, Codex und Claude

```mermaid
flowchart LR
  terminal[Authentischer lokaler Start] --> cli[Factory-Steuerung]
  cli <-->|Geprüfte Sitzung und begrenzte Daten| bound[Gebundener Skill]
  app[Ungebundene App] --> direct[Direkter CLI-Aufruf]
  direct --> blocked[Geschützten Zugriff ablehnen]
  cli --> target[Ziel, Profil und effektive Rechte prüfen]
  target -->|Passender Skill oder lokaler Nutzer| run[Planung, Umsetzung und getrennte Reviews]
  target -->|Unklar oder fremd| blocked
  run --> files[Lokale Prüfunterlagen]
  run --> gate{Lokales Gate}
  gate -->|grün| pr[PR im Zielrepository]
  gate -->|rot| stop[Kein Push und kein PR]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-4](../plan/offene-fragen.yaml).

## Zuständigkeiten

Der Nutzer startet die lokale Steuerung unabhängig von der App.
Die Steuerung bindet einen von ihr gestarteten Client an die geprüfte
Sitzung. Der passende Skill übermittelt Aufträge nur über diesen Kanal
und zeigt ausschließlich freigegebene Ergebnisse an. Ein direkter Aufruf
der CLI aus einer ungeprüften App kann die technische Version lesen,
aber keine geschützte Aktion auslösen. Das Zielrepository braucht
keine Skill-Dateien.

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
