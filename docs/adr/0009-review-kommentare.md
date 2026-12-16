# ADR-0009 · Review-Kommentare nach Profil bearbeiten

```mermaid
flowchart TD
  pr[Offener Ziel-PR der Factory] --> new[Neue Review-Kommentare erkennen]
  new --> check[Am aktuellen Code und Auftrag bewerten]
  check -->|Kein Änderungsbedarf| record[Bewertung lokal festhalten]
  check -->|Änderung begründet| profile{Profil}
  profile -->|firma| propose[Änderung und Begründung vorlegen]
  propose --> decide{Entscheidung des Nutzers}
  decide -->|Offen| wait[Ohne Änderung warten]
  decide -->|Abgelehnt| record
  decide -->|Zugestimmt| change[Änderung umsetzen]
  profile -->|privat| change
  change --> reviews[Lokale Checks und unabhängige Reviews]
  reviews --> gate{Gate}
  gate -->|Grün| update[Bestehenden PR aktualisieren]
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

## Firma

Die Factory legt dem Nutzer den Befund, die vorgeschlagene Änderung und die
Begründung vor. Erst seine ausdrückliche Zustimmung erlaubt die Umsetzung
dieses Vorschlags. Bei Ablehnung oder ausbleibender Antwort bleibt der Code
unverändert. Ändert sich die Grundlage des Vorschlags, bewertet die Factory
ihn erneut und legt einen geänderten Vorschlag wieder zur Entscheidung vor.

Die Zustimmung zur Umsetzung ersetzt nicht die vorgeschriebene menschliche
Freigabe des neuen Commits mit `Geprüft:`.

## Privat

Die Factory setzt begründete Änderungen innerhalb des Auftrags selbstständig
um. Dazu ist keine Einzelbestätigung nötig. Sie hält auch fest, warum sie
einen Hinweis verworfen hat.

## Nacharbeit

Für beide Profile gelten die Regeln aus [ADR-0004](0004-lokale-factory.md).
Nach Änderungen prüft die Factory den neuen Stand lokal. Nur bei grünem Gate
aktualisiert sie den bestehenden PR und dessen [Zusammenfassung](0005-lokale-pruefergebnisse.md).
Die Ziel-CI bleibt unverändert. Der [lokale Hintergrunddienst](0010-hintergrunddienst.md)
fragt die offenen PRs regelmäßig ab, auch wenn der Chat geschlossen ist.
