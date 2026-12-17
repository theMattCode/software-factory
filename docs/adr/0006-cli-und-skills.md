# ADR-0006 · Eine lokale CLI für Terminal, Codex und Claude

```mermaid
flowchart LR
  terminal[Terminal] --> cli[Lokale Factory-CLI]
  codex[Codex-Skill] --> cli
  claude[Claude-Skill] --> cli
  cli --> target[Ziel und Profil prüfen]
  target --> run[Planung, Umsetzung und getrennte Reviews]
  run --> files[Lokale Prüfunterlagen]
  run --> gate{Lokales Gate}
  gate -->|grün| pr[PR im Zielrepository]
  gate -->|rot| stop[Kein Push und kein PR]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-4](../plan/offene-fragen.yaml).

## Zuständigkeiten

Die CLI ist direkt im Terminal aufrufbar. Je ein Skill für Codex und Claude
nimmt den Auftrag im Chat entgegen, übergibt ihn mit dem Ziel an dieselbe CLI
und zeigt Rückfragen und Ergebnisse an. Beide Skills verwenden die lokal
installierte Factory. Das Zielrepository braucht keine Skill-Dateien.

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
