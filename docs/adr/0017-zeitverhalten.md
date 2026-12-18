# ADR-0017 · Laufzeit und Überwachung

> [Current release](0023-skills-only.md) · Check the 24-hour reminder threshold during a requested pass. Time never grants approval.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  service[Laufender PR-Dienst] -->|Alle fünf Minuten| check{Abfrage für diesen PR aktiv?}
  check -->|Ja| wait[Weiterlaufen lassen]
  check -->|Nein| query[PR unter Beachtung externer Wartezeiten abfragen]
  query --> due{Freigabe für itdesign seit mindestens 24 Stunden offen?}
  due -->|Ja| remind[Lokal erinnern]
  due -->|Nein| next[Regulär weiter überwachen]
```

Am 17.12.2026 vom Auftraggeber entschieden. Siehe [LF-20](../plan/offene-fragen.yaml).

## Laufende Arbeiten

Die Factory setzt für automatische Schritte keine Zeitlimits. Das gilt auch
für Modellaufrufe, Builds, Tests, Git, GitHub und lokale Unterprozesse. Eine
lange Laufzeit löst weder Abbruch noch Wiederholung oder Freigabe aus.
Ein hängender Prozess kann daher bis zum manuellen Eingriff Ressourcen belegen.

Externe Dienste und Werkzeuge können einen Aufruf selbst abbrechen. Bei
Fehlern oder manuellem Abbruch bleibt die Prüfung unvollständig. Die Factory
sichert das Fehlerdossier, hält die Reservierung bis zum belegten Prozessende
und gleicht mögliche [Teilerfolge](0013-wiederaufnahme.md) vor einer Wiederholung ab.

## Überwachung

Der [manuell gestartete Dienst](0010-hintergrunddienst.md) prüft erfasste
PRs alle fünf Minuten. Eine laufende Abfrage desselben PRs wird weder
abgebrochen noch doppelt gestartet. Externe Wartezeiten haben Vorrang.

Nach 24 Stunden ausstehender Freigabe im Profil itdesign für den aktuellen Head erinnert
die Factory lokal. Kommentare und Dienstneustarts verschieben den Beginn
der Wartezeit nicht. Nach einer Pause prüft der Dienst vor einer überfälligen
Erinnerung, ob die Freigabe noch aussteht. Zeitablauf erteilt keine Freigabe.
