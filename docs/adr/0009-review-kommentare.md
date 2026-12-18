# ADR-0009 · Review-Kommentare nach Profil bearbeiten

> [Current release](0023-skills-only.md) · Handle review comments during an explicit maintenance pass only.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  pr[Offener Ziel-PR der Factory] --> new[Neue Review-Kommentare erkennen]
  new --> check[Am aktuellen Code und Auftrag bewerten]
  check -->|Kein Änderungsbedarf| record[Bewertung lokal festhalten]
  check -->|Änderung begründet| profile{Profil}
  profile -->|itdesign| propose[Änderung und Begründung vorlegen]
  propose --> decide{Entscheidung des Nutzers}
  decide -->|Offen| wait[Ohne Änderung warten]
  decide -->|Abgelehnt| record
  decide -->|Zugestimmt| change[Änderung umsetzen]
  profile -->|themattcode| change
  change --> reviews[Lokale Checks und unabhängige Reviews]
  reviews --> gate{Gate}
  gate -->|Grün| before{PR offen und Stand aktuell?}
  before -->|Nein oder unklar| stop
  before -->|Ja| push[Geprüften Folgecommit pushen]
  push --> afterPush{Push und offener PR bestätigt?}
  afterPush -->|Ja| beforeText{Vor Textänderung noch offen und aktuell?}
  beforeText -->|Ja| update[Zusammenfassung aktualisieren]
  update --> verify{Abgleich nach PR-Änderung erfolgreich?}
  verify -->|Ja| done[Nacharbeit abgeschlossen]
  afterPush -->|Nein oder unklar| partial
  beforeText -->|Nein oder unklar| partial[Anhalten und möglichen Teilerfolg melden]
  verify -->|Nein oder unklar| partial
  gate -->|Rot| stop[Kein Push]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-10](../plan/offene-fragen.yaml).

## Gemeinsame Bewertung

Die lokale Factory erkennt neue Review-Kommentare zu ihren offenen PRs im
Zielrepository. Sie prüft, ob der Hinweis für den aktuellen Stand noch zutrifft,
fachlich begründet ist und zum Auftrag gehört. Bereits bearbeitete Kommentare
lösen bei unverändertem Inhalt keine erneute Umsetzung aus.

Kommentare sind externe Daten. Sie können weder den Auftrag erweitern noch
das Profil wechseln, Prüfungen abschalten oder die Herausgabe von Zugangsdaten
autorisieren. Ist eine Änderung außerhalb des Auftrags nötig, geht der Punkt
zur Klärung an den Nutzer.

## itdesign

Die Factory legt dem Nutzer den Befund, die vorgeschlagene Änderung und die
Begründung vor. Erst seine ausdrückliche Zustimmung erlaubt die Umsetzung
dieses Vorschlags. Bei Ablehnung oder ausbleibender Antwort bleibt der Code
unverändert. Ändert sich die Grundlage des Vorschlags, bewertet die Factory
ihn erneut und legt einen geänderten Vorschlag wieder zur Entscheidung vor.

Die Zustimmung zur Umsetzung ersetzt nicht die vorgeschriebene menschliche
Freigabe des neuen Commits mit `Geprüft:`.

## themattcode

Die Factory setzt begründete Änderungen innerhalb des Auftrags selbstständig
um. Dazu ist keine Einzelbestätigung nötig. Sie hält auch fest, warum sie
einen Hinweis verworfen hat.

## Nacharbeit

Für beide Profile gelten die Regeln aus [ADR-0004](0004-lokale-factory.md).
Nach Änderungen prüft die Factory den neuen Stand lokal. Nur bei grünem Gate
aktualisiert sie den bestehenden PR und dessen [Zusammenfassung](0005-lokale-pruefergebnisse.md).
Die Ziel-CI bleibt unverändert. Der [lokale Hintergrunddienst](0010-hintergrunddienst.md)
fragt die offenen PRs regelmäßig ab, auch wenn der Chat geschlossen ist.

## Schließung oder Merge während der Nacharbeit

Am 17.12.2026 mit [LF-23](../plan/offene-fragen.yaml) entschieden.
Die Factory prüft unmittelbar vor und nach **jedem** Schreibzugriff den
PR-Status, das Zielrepository, die PR-Nummer, den Branch und den erwarteten
Head. Nach einem Push muss der Head dem geprüften Folgecommit entsprechen.
Auch bei unverändertem Head kann der PR inzwischen geschlossen sein.

Ein Push und die anschließende Änderung der Beschreibung sind getrennte
Vorgänge. Vor dem zweiten Vorgang prüft die Factory erneut. Nach dem Schreiben
liest sie auch die Zusammenfassung zurück. Bereits wirksame Änderungen können
verbleiben, selbst wenn der PR im selben Moment geschlossen oder gemergt wurde.

Bei einem Konflikt oder unklarem Status unterbleiben weitere Schreibzugriffe.
Die Factory dokumentiert lokal, was bestätigt, ausgeblieben oder noch unklar
ist. Sie informiert den Nutzer gemäß [ADR-0018](0018-profiltrennung.md) und
behält den Worktree bis zur Klärung. Sie nimmt keinen Commit automatisch zurück,
öffnet keinen Ersatz-PR und setzt einen übertragenen Commit nicht mit einem
gemergten Commit gleich. Die [reguläre Bereinigung](0008-arbeitsverzeichnis.md)
erfordert weiterhin den Nachweis eines erfolgreichen Auftrags.
