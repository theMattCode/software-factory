# ADR-0018 · Chat-Ausgaben automatisch nach Profil trennen

> [Current release](0023-skills-only.md) · Keep Codex on itdesign and Claude Code on themattcode. Never combine private details.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  source[Gemeinsame lokale Übersicht] --> available{Vermittler und aktueller Stand verlässlich?}
  available -->|Nein| error[Nur neutrale lokale Störungsmeldung]
  available -->|Ja| filter{Empfänger lokal nachgewiesen?}
  filter -->|Interaktiver Nutzer| cli[CLI · Alle Details]
  filter -->|Codex| codex[itdesign · Details und Anzahl für themattcode]
  filter -->|Claude| claude[themattcode · Details und Anzahl für itdesign]
  filter -->|Unklar| count[Nur Gesamtzahl offener Entscheidungen]
  codex --> transport{Rein lokale Anzeige?}
  claude --> transport
  count --> transport
  transport -->|Ja| view[Gefiltert anzeigen]
  transport -->|Nein| consent{Externer Empfänger bekannt und Übermittlung bestätigt?}
  transport -->|Unklar| stop[Keine Chat-Ausgabe]
  consent -->|Nein| stop
  consent -->|Ja| send[Nur bestätigten Inhalt senden]
```

Am 17.12.2026 vom Auftraggeber entschieden. Siehe [LF-21](../plan/offene-fragen.yaml).

## Entscheidung

Die Factory nutzt die [lokale Profilzuordnung](0007-profilzuordnung.md)
und prüft vor jeder Ausgabe, wer sie erhält. Die lokale CLI zeigt dem
interaktiven Nutzer die vollständige Übersicht. Codex erhält Details aus
dem Profil `itdesign`, Claude aus `themattcode`. Vom jeweils anderen Profil erscheint
ausschließlich die Anzahl offener Entscheidungen über alle Projekte hinweg.
Diese Tabelle begrenzt den Inhalt vor jedem Transport. Kein Dialog darf
sie erweitern. Ein rein lokales Anzeigen der gefilterten Sicht erfordert
keine zusätzliche Zustimmung. Vor der Weitergabe an einen externen Chat-
oder Modelldienst gilt [LF-30 A](0021-aktionsfreigaben.md), einschließlich
Zahlen, Status, Rückfragen, Vorschauen und Werkzeugergebnissen.
Die Vorschau zur Freigabe bleibt lokal. Bei unklarem Transport keine
Ausgabe an den Chat, auch keine Zahl. Die lokale CLI bleibt verfügbar,
soweit die Verfügbarkeitsprüfung erfolgreich ist.

Diese Sichten setzen einen erreichbaren, authentischen Vermittler mit
verlässlichem aktuellem Stand voraus. Bei [Ausfall](0019-vermittler.md)
gilt für alle Empfänger ausschließlich die neutrale lokale Störungsmeldung.

Beispiel mit zwei Entscheidungen für `itdesign` und drei für `themattcode`

| Empfänger | Sichtbare Details | Zusätzliche Angabe |
|---|---|---|
| Nutzer in der lokalen CLI | Alle fünf Entscheidungen | – |
| Codex | Zwei Entscheidungen für `itdesign` | Drei weitere offen |
| Claude | Drei Entscheidungen für `themattcode` | Zwei weitere offen |
| Unbekannter Empfänger | Keine | Fünf offen |

## Grenzen

Die Factory filtert lokal, bevor Daten einen Skill oder ein Modell erreichen.
Das gilt für Übersicht, Laufakten, Rückfragen, Fehler und PR-Vorschau.
Auch gezielte Abfragen nach Projekt oder Lauf dürfen die fremde Anzahl nicht
weiter aufschlüsseln. Ohne gesicherte Profilzuordnung bleiben die betroffenen
Details lokal. Konflikte klärt der Nutzer in der CLI.

Ein direkter CLI-Aufruf durch einen Skill begründet keinen interaktiven
Nutzerzugriff. Die Trennung gilt für alle von der Factory gesteuerten
Zugriffe einschließlich Dateioperationen. Für direkte App-Zugriffe außerhalb
dieser Abläufe gilt das akzeptierte Restrisiko aus [ADR-0021](0021-aktionsfreigaben.md). Ist nur die Empfängerzuordnung unklar, darf der geprüfte Vermittler
ausschließlich die aktuelle Gesamtzahl ausgeben. Ohne sichtbare Vorschau kann ein Chat die Veröffentlichung nicht
bestätigen. Der Nutzer kann die Vorschau in der lokalen CLI aufrufen.

Die [Systembenachrichtigung](0010-hintergrunddienst.md) bleibt profilneutral.
Das Schließen eines Hinweises oder der Wechsel des Clients ändert keine Entscheidung.
