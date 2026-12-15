---
ebene: 5
status: ready
---
```mermaid
flowchart LR
  marker[Marker ausgeben] --> workflow[Workflow anbinden]
  publish[Kommentar auswählen und schreiben] --> workflow
```

| Aufgabe | Ergebnis | Bezug |
|---|---|---|
| Marker | Vollständiges und gekürztes Dossier beginnen mit derselben Markerzeile. | AK-1 |
| Veröffentlichung | Python-Skript liest alle Seiten und wählt die Schreiboperation aus. | AK-2, AK-3, AK-4, AK-5 |
| Workflow | Job nutzt das Skript ohne pauschalen Fallback. Tests und actionlint bestehen. | AK-1, AK-2, AK-3, AK-4, AK-5 |
