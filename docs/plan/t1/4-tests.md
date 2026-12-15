---
ebene: 4
status: ready
---
```mermaid
flowchart LR
  ak1[AK-1] --> t1[T1-01 Marker und Kürzung]
  ak2[AK-2] --> t2[T1-02 Erstveröffentlichung]
  ak2 --> t3[T1-03 Ähnliche Marker]
  ak3[AK-3] --> t4[T1-04 Wiederholung und Seitenwechsel]
  ak2 --> t5[T1-05 Kopie und Mehrfachtreffer]
  ak3 --> t5
  ak5[AK-5] --> t5
  ak5 --> t4
  ak4[AK-4] --> t6[T1-06 Lesefehler und ungültiges JSON]
  ak4 --> t7[T1-07 Schreibfehler]
  ak4 --> t2
  ak4 --> t4
```

# T1 · Testfälle

Ein lokaler Ersatz für `gh api` liefert die vorbereiteten Seiten und protokolliert
Methode, Pfad und JSON-Eingabe. Für den Test-PR `demo/projekt#42` ist der
Listenpfad `repos/demo/projekt/issues/42/comments`. Jeder Durchlauf beginnt
mit einem leeren Aufrufprotokoll. Als Bot gilt hier `github-actions[bot]`. Erfolgsfälle verlangen Exitcode 0.

## T1-01 · Marker und Kürzung

- **Ziel** — Der Marker bleibt beim Kürzen erhalten.
- **Vorbedingung** — Ein kurzes Dossier und eines mit genügend Inhalt, um die Kürzung auszulösen.
- **Schritte** — Beide Varianten erzeugen. Volltext und Kommentar jeweils bis zum ersten Zeilenumbruch ohne Trimmen vergleichen. Beim langen Beispiel die tatsächliche Kürzung anhand der Textlänge prüfen.
- **Erwartung** — Alle vier ersten Zeilen lauten exakt `<!-- factory-dossier -->`. Beim langen Beispiel ist der Kommentar kürzer als der Volltext.

## T1-02 · Erstveröffentlichung

- **Ziel** — Genau einen Kommentar im aktuellen PR anlegen.
- **Vorbedingung** — Die Kommentarliste ist leer. Der Kommentar enthält Anführungszeichen, Zeilenumbrüche und den wörtlichen Text `$(echo Probe)`.
- **Schritte** — Veröffentlichen und die JSON-Eingabe dekodieren.
- **Erwartung** — Nach erfolgreicher Abfrage genau ein POST auf den Listenpfad. Das Feld `body` entspricht dem gesamten Kommentar einschließlich des wörtlichen Textes. Keine weiteren Schreibaufrufe.

## T1-03 · Ähnliche Marker

- **Ziel** — Falsche Treffer ausschließen.
- **Vorbedingung** — Bot-Kommentare auf zwei Seiten enthalten jeweils eine der Varianten `<!-- factory-report -->`, den Dossiermarker erst in Zeile zwei oder den Marker mit angehängtem Text in Zeile eins.
- **Schritte** — Veröffentlichen und die Reihenfolge der Aufrufe prüfen.
- **Erwartung** — Erst nach Auswertung beider Seiten genau ein POST auf den Listenpfad. Alle vorhandenen Kommentare bleiben unverändert.

## T1-04 · Wiederholung und Seitenwechsel

- **Ziel** — Bei erneutem Lauf dieselbe Kommentar-ID verwenden.
- **Vorbedingung** — Der in T1-02 erzeugte Bot-Kommentar hat ID 17. Ein späterer Kommentar desselben Bots mit ID 18 enthält keinen Marker.
- **Schritte** — Ein geändertes Dossier veröffentlichen. Den Fall jeweils mit ID 17 auf der ersten und auf der zweiten von drei Seiten ausführen. ID 18 steht jeweils auf der letzten Seite.
- **Erwartung** — Nach vollständiger Suche genau ein PATCH auf `repos/demo/projekt/issues/comments/17` mit dem neuen Kommentar als `body`. ID 18 bleibt unverändert. Kein POST.

## T1-05 · Kopie und Mehrfachtreffer

- **Ziel** — Die Auswahlregel aus [T1-F1](offene-fragen.yaml) prüfen.
- **Vorbedingung** — Alle Kommentare beginnen mit der exakten Markerzeile. In Fall A stammen die Kopien von einem Menschen und von `anderer[bot]`. In Fall B kommt ein Kommentar von `github-actions[bot]` mit ID 17 hinzu. In Fall C steht auf einer weiteren Seite ein zweiter Kommentar von `github-actions[bot]` mit ID 19 und neuerem Zeitstempel.
- **Schritte** — Die drei Fälle getrennt veröffentlichen und Exitcode, Meldung, Schreibmethode und Ziel erfassen.
- **Erwartung** — A erzeugt genau einen POST auf den Listenpfad. B erzeugt genau einen PATCH auf `repos/demo/projekt/issues/comments/17`. Beide Läufe gelingen. C endet mit Fehlerstatus und einer Meldung, die mehrere passende Dossier-Kommentare als Ursache nennt. Kein Schreibversuch in C. Fremde Kopien bleiben in allen Fällen unverändert.

## T1-06 · Lesefehler und ungültiges JSON

- **Ziel** — Ein unvollständiges Suchergebnis darf keinen Schreibzugriff auslösen.
- **Vorbedingung** — Seite eins enthält einmal keinen Treffer und einmal einen passenden Bot-Kommentar. Auf Seite zwei scheitert die Abfrage oder liefert trotz Exitcode 0 ungültiges JSON.
- **Schritte** — Alle vier Kombinationen ausführen.
- **Erwartung** — Der Schritt endet jeweils mit Fehlerstatus und verständlicher Fehlermeldung. Weder POST noch PATCH wurde versucht.

## T1-07 · Schreibfehler

- **Ziel** — Fehler beim Anlegen und Aktualisieren an den Job weitergeben.
- **Vorbedingung** — Bei T1-02 schlägt der POST fehl, bei T1-04 der PATCH. Die Suche gelingt jeweils.
- **Schritte** — Beide Varianten ausführen. Schrittstatus, Aufrufprotokoll und Fehlermeldung prüfen.
- **Erwartung** — Jeweils genau ein fehlgeschlagener Schreibversuch, kein Ersatz-POST. Der Schritt meldet den Fehler ohne den Testwert von GH_TOKEN auszugeben und endet mit Fehlerstatus.
