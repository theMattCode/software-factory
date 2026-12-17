# ADR-0018 · Chat-Ausgaben automatisch nach Profil trennen

```mermaid
flowchart TD
  source[Gemeinsame lokale Übersicht] --> filter{Empfänger lokal nachgewiesen?}
  filter -->|Interaktiver Nutzer| cli[CLI · Alle Details]
  filter -->|Codex| codex[Firma · Details und Anzahl privater Entscheidungen]
  filter -->|Claude| claude[Privat · Details und Anzahl geschäftlicher Entscheidungen]
  filter -->|Unklar| count[Nur Gesamtzahl offener Entscheidungen]
```

Am 17.12.2026 vom Auftraggeber entschieden. Siehe [LF-21](../plan/offene-fragen.yaml).

## Entscheidung

Die Factory nutzt die [lokale Profilzuordnung](0007-profilzuordnung.md)
und prüft vor jeder Ausgabe, wer sie erhält. Die lokale CLI zeigt dem
interaktiven Nutzer die vollständige Übersicht. Codex erhält Details aus
dem Profil `firma`, Claude aus `privat`. Vom jeweils anderen Profil erscheint
ausschließlich die Anzahl offener Entscheidungen über alle Projekte hinweg.
Eine Einzelfreigabe im Chat ist nicht vorgesehen.

Beispiel mit zwei geschäftlichen und drei privaten Entscheidungen

| Empfänger | Sichtbare Details | Zusätzliche Angabe |
|---|---|---|
| Nutzer in der lokalen CLI | Alle fünf Entscheidungen | – |
| Codex | Zwei geschäftliche Entscheidungen | Drei weitere offen |
| Claude | Drei private Entscheidungen | Zwei weitere offen |
| Unbekannter Empfänger | Keine | Fünf offen |

## Grenzen

Die Factory filtert lokal, bevor Daten einen Skill oder ein Modell erreichen.
Das gilt für Übersicht, Laufakten, Rückfragen, Fehler und PR-Vorschau.
Auch gezielte Abfragen nach Projekt oder Lauf dürfen die fremde Anzahl nicht
weiter aufschlüsseln. Ohne gesicherte Profilzuordnung bleiben die betroffenen
Details lokal. Konflikte klärt der Nutzer in der CLI.

Ein direkter CLI-Aufruf durch einen Skill begründet keinen interaktiven
Nutzerzugriff. Die Umsetzung muss die Trennung auch bei direktem Dateizugriff
nachweisen. Ist der Empfänger unklar, darf nur die Gesamtzahl ausgegeben
werden. Ohne sichtbare Vorschau kann ein Chat die Veröffentlichung nicht
bestätigen. Der Nutzer kann die Vorschau in der lokalen CLI aufrufen.

Die [Systembenachrichtigung](0010-hintergrunddienst.md) bleibt profilneutral.
Das Schließen eines Hinweises oder der Wechsel des Clients ändert keine Entscheidung.
