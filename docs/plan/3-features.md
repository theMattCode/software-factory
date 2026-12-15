---
ebene: 3
status: ready
---
```mermaid
sequenceDiagram
  participant Job as Dossier-Job
  participant API as GitHub
  Job->>API: Kommentare des PR abrufen
  API-->>Job: Alle Seiten
  alt Kein Treffer
    Job->>API: Dossier anlegen
  else Eindeutiger Treffer
    Job->>API: Dossier anhand der ID aktualisieren
  else Mehrere Treffer
    Job->>Job: Fehler melden und ohne Schreiben abbrechen
  end
```

# T1 · Ein aktuelles Dossier pro PR

Als Reviewer möchte ich das Dossier über einen stabilen Kommentarlink wiederfinden.

- **AK-1** Die erste Zeile von Dossier und Kommentar lautet exakt `<!-- factory-dossier -->`, auch bei Kürzung des Kommentars.
- **AK-2** Nur Kommentare von `github-actions[bot]` mit exakter erster Markerzeile zählen. Nach vollständiger Suche ohne Treffer entsteht genau ein neuer Kommentar. Fremde Marker und Marker im Fließtext bleiben unberührt.
- **AK-3** Ein eindeutiger Treffer auf einer beliebigen Seite wird anhand seiner ID aktualisiert, auch wenn der Bot später etwas anderes kommentiert hat.
- **AK-4** Bei Lese-, Dekodier- oder Schreibfehlern schlägt der Schritt fehl. Es gibt keinen Ersatz-POST.
- **AK-5** Bei mehreren Treffern meldet der Schritt die Mehrdeutigkeit und endet mit Fehlerstatus ohne Schreibversuch.
