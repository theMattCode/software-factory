---
ebene: 5
status: ready
---
```mermaid
flowchart LR
  marker[Marker ausgeben] --> workflow[Workflow anbinden]
  publish[Kommentar auswählen und schreiben] --> workflow
  isolation[Schreibrecht isolieren] --> workflow
  log[Protokollierung] --> publish
  consistency[Suchläufe vergleichen] --> publish
  archive[Archiv prüfen] --> publish
```

| Aufgabe | Ergebnis | Bezug |
|---|---|---|
| Marker | Vollständiges und gekürztes Dossier beginnen mit derselben Markerzeile. | AK-1 |
| Veröffentlichung | Python-Skript liest alle Seiten und wählt die Schreiboperation aus. | AK-2, AK-3, AK-4, AK-5 |
| Workflow | Job nutzt das Skript ohne pauschalen Fallback. Tests und actionlint bestehen. | AK-1, AK-2, AK-3, AK-4, AK-5 |
| Isolation | Schreibrecht aus dem PR-Job entfernen, separaten Workflow mit Herkunftsprüfung einrichten und Inbetriebnahme dokumentieren. | AK-6, AK-7 |
| Protokollierung | API-Ausgaben abfangen und ausschließlich sichere Statusmeldungen ausgeben. | AK-8 |
| Ausgabe | Checkbericht nur im Volltext als bisherigen Auszug behalten, Kommentartext mit Hinweis auf 60.000 Zeichen begrenzen. | AK-1, AK-8 |
| Veröffentlichung absichern | Laufversion vergleichen und inaktiven Inhalt mit verifizierter Herkunft einrahmen. | AK-7, AK-9 |
| Konsistenz | Zwei vollständige Suchen vergleichen, bei Änderungen abbrechen und die gewählte ID dynamisch prüfen. | AK-2, AK-3, AK-4, AK-5 |
| Archivprüfung | Lokalen Header und Zentralverzeichnis abgleichen und Lesefehler je Phase ohne fremde Daten melden. | AK-4, AK-7, AK-8 |
