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
  ak4[AK-4] --> t6[T1-06 Lesefehler und ungültiges JSON]
  ak4 --> t7[T1-07 Schreibfehler]
  ak6[AK-6] --> t8[T1-08 Workflow-Isolation]
  ak6 --> t11[T1-11 ZIP und Text]
  ak7[AK-7] --> t9[T1-09 Herkunft und PR]
  ak7 --> t10[T1-10 Artefaktauswahl]
  ak7 --> t11
  ak8[AK-8] --> t12[T1-12 Sichere Protokollierung]
  ak8 --> t8
  ak8 --> t1
  ak4 --> t11
  ak9[AK-9] --> t13[T1-13 Sichere Darstellung]
  ak9 --> t14[T1-14 Aktualitätsordnung]
  ak8 --> t14
  ak4 --> t15[T1-15 Skriptdownload]
  ak6 --> t15
  ak8 --> t15
  ak9 --> t16[T1-16 Warteschlange]
  ak7 --> t17[T1-17 Fehler vor Überspringen]
  ak9 --> t17
  ak5 --> t17
  ak2 --> t18[T1-18 Seitenabruf und Stabilität]
  ak3 --> t18
  ak4 --> t18
  ak4 --> t19[T1-19 Fehlerphasen]
  ak7 --> t19
  ak8 --> t19
```

# T1 · Testfälle

Ein lokaler Ersatz für `gh api` liefert die vorbereiteten Seiten und protokolliert
Methode, Pfad und JSON-Eingabe. Für den Test-PR `demo/projekt#42` ist der
Listenpfad `repos/demo/projekt/issues/42/comments`. Jeder Durchlauf beginnt
mit einem leeren Aufrufprotokoll. Als Bot gilt hier `github-actions[bot]`. Erfolgsfälle verlangen Exitcode 0.

Bei allen Veröffentlichungstests die Standardausgabe und Fehlerausgabe des
Veröffentlichungsschritts getrennt vom Aufrufprotokoll des API-Ersatzes erfassen.
Für Kommentartexte, Autorennamen und `GH_TOKEN` eindeutige Testwerte verwenden.
Beide Ausgaben müssen frei von Kommentarinhalt, personenbezogenen Angaben und
Zugangsdaten bleiben. Dazu auch die Testwerte in beiden Ausgaben ausschließen.
Nach jedem erfolgreichen Schreiben müssen Methode, PR-Nummer und Kommentar-ID
in der Erfolgsmeldung mit dem Aufruf und der API-Antwort übereinstimmen.

## T1-01 · Marker, Kürzung und Checkbericht

- **Ziel** — Kürzung des Kommentartexts unabhängig vom Rohbericht prüfen.
- **Vorbedingung** — Kurzer Kontrollfall und über 60.000 Zeichen Befunde mit eindeutigem Endwert. Beide erhalten per `--checks-report` einen Bericht mit Testwerten am Anfang und jenseits von 15.000 Zeichen.
- **Schritte** — Volltext und Kommentar erzeugen, die erste Zeile ohne Trimmen vergleichen. Den Workflow-Upload des vollständigen Berichts prüfen.
- **Erwartung** — Beide Ausgaben beginnen exakt mit `<!-- factory-dossier -->`. Der kurze Kommentar enthält den Endwert ungekürzt. Beim langen Fall steht der Endwert nur im Volltext. Der Kommentar enthält einen Kürzungshinweis und bleibt inklusive Hinweis bei höchstens 60.000 Zeichen. Nur der Volltext enthält den Anfang des Rohberichts bis 15.000 Zeichen. Der gesamte Rohbericht bleibt im checks-Artefakt, kein Berichtswert im Kommentar.

## T1-02 · Erstveröffentlichung

- **Ziel** — Genau einen Kommentar im aktuellen PR anlegen.
- **Vorbedingung** — Die Kommentarliste ist leer. Der API-Ersatz gibt beim Anlegen die Kommentar-ID 17 zurück. Der Kommentar enthält Anführungszeichen, Zeilenumbrüche und den wörtlichen Text `$(echo Probe)`.
- **Schritte** — Veröffentlichen und die JSON-Eingabe dekodieren.
- **Erwartung** — Nach erfolgreicher Abfrage genau ein POST auf den Listenpfad. Das Feld `body` entspricht dem formatierten Kommentar nach T1-13 einschließlich des wörtlichen Textes. Keine weiteren Schreibaufrufe. Das Erfolgsprotokoll nennt POST, PR 42 und Kommentar-ID 17.

## T1-03 · Ähnliche Marker

- **Ziel** — Falsche Treffer ausschließen.
- **Vorbedingung** — Bot-Kommentare auf zwei Seiten enthalten jeweils eine der Varianten `<!-- factory-report -->`, den Dossiermarker erst in Zeile zwei oder den Marker mit angehängtem Text in Zeile eins. Zwei weitere Bot-Kommentare tragen in Zeile eins den Marker mit genau einem führenden bzw. einem nachgestellten Leerzeichen.
- **Schritte** — Veröffentlichen und die Reihenfolge der Aufrufe prüfen.
- **Erwartung** — Erst nach Auswertung beider Seiten genau ein POST auf den Listenpfad. Alle vorhandenen Kommentare bleiben unverändert.

## T1-04 · Wiederholung und Seitenwechsel

- **Ziel** — Bei erneutem Lauf dieselbe Kommentar-ID verwenden.
- **Vorbedingung** — Der in T1-02 erzeugte Bot-Kommentar hat ID 17. Ein späterer Kommentar desselben Bots mit ID 18 enthält keinen Marker.
- **Schritte** — Ein geändertes Dossier veröffentlichen. Den Fall jeweils mit ID 17 auf der ersten und auf der zweiten von drei Seiten ausführen. ID 18 steht jeweils auf der letzten Seite. Separat ID 23 als einzigen Treffer und ID 17 als unbeteiligten Kommentar verwenden.
- **Erwartung** — Nach vollständiger Suche genau ein PATCH auf `repos/demo/projekt/issues/comments/17` mit dem nach T1-13 formatierten Kommentar als `body`. ID 18 bleibt unverändert. Kein POST. Das Erfolgsprotokoll nennt PATCH, PR 42 und Kommentar-ID 17. Im separaten Fall verwenden PATCH-Pfad, API-Antwort und Protokoll ausschließlich die Ziel-ID 23. ID 17 bleibt unverändert.

## T1-05 · Kopie und Mehrfachtreffer

- **Ziel** — Die Auswahlregel aus [T1-F1](offene-fragen.yaml) prüfen.
- **Vorbedingung** — Alle Kommentare beginnen mit der exakten Markerzeile. In Fall A stammen die Kopien von einem Menschen und von `anderer[bot]`. In Fall B kommt ein Kommentar von `github-actions[bot]` mit ID 17 hinzu. In Fall C steht auf einer weiteren Seite ein zweiter Kommentar von `github-actions[bot]` mit ID 19 und neuerem Zeitstempel. Fall D verwendet dieselben Kommentare wie C, aber ID 17 und ID 19 stehen auf derselben Seite.
- **Schritte** — Die vier Fälle getrennt veröffentlichen und Exitcode, Meldung, Schreibmethode und Ziel erfassen.
- **Erwartung** — A erzeugt genau einen POST auf den Listenpfad. B erzeugt genau einen PATCH auf `repos/demo/projekt/issues/comments/17`. Beide Läufe gelingen. C und D enden jeweils mit Fehlerstatus und einer Meldung, die mehrere passende Dossier-Kommentare als Ursache nennt. Kein Schreibversuch in C oder D. Fremde Kopien bleiben in allen Fällen unverändert.

## T1-06 · Lesefehler und ungültiges JSON

- **Ziel** — Ein unvollständiges Suchergebnis darf keinen Schreibzugriff auslösen.
- **Vorbedingung** — Seite eins enthält einmal keinen Treffer und einmal einen passenden Bot-Kommentar. Auf Seite zwei scheitert die Abfrage oder liefert trotz Exitcode 0 ungültiges JSON.
- **Schritte** — Alle vier Kombinationen jeweils im ersten und im zweiten Durchlauf ausführen.
- **Erwartung** — Der Schritt endet jeweils mit Fehlerstatus und verständlicher Fehlermeldung. Weder POST noch PATCH wurde versucht.

## T1-07 · Schreibfehler

- **Ziel** — Fehler beim Anlegen und Aktualisieren an den Job weitergeben.
- **Vorbedingung** — Bei T1-02 schlägt der POST fehl, bei T1-04 der PATCH. Zusätzlich für beide Methoden einen API-Aufruf mit Exitcode null und ungültiger JSON-Antwort simulieren. Die Suche gelingt jeweils.
- **Schritte** — Alle vier Varianten ausführen. Schrittstatus, Aufrufprotokoll und Fehlermeldung prüfen.
- **Erwartung** — Jeweils genau ein Schreibversuch, keine Wiederholung und kein Ersatz-POST. Auch bei ungültiger Antwort nur eine bereinigte Fehlermeldung, keine Erfolgsmeldung. Der Schritt meldet den Fehler ohne den Testwert von GH_TOKEN auszugeben und endet mit Fehlerstatus.

## T1-08 · Workflow-Isolation

- **Ziel** — Manipulierter PR-Code erhält keinen Zugriff auf die Veröffentlichung.
- **Vorbedingung** — Beide Workflows und ein nachgebildeter PR mit geändertem Skript und Workflow liegen vor.
- **Schritte** — Trigger, Rechte, Skriptquelle, Schritte und Datenübergabe statisch prüfen. Den vertrauenswürdigen Publisher aus einem Verzeichnis mit fremdem Python-Code starten, der bei Ausführung eine Prüfdatei anlegen würde.
- **Erwartung** — Der Dossier-Job besitzt kein PR-Schreibrecht. Er behält den bisherigen Upload mit `always()` und lädt separat nur `dossier-kommentar.md` als `dossier-comment-${{ github.run_attempt }}` hoch. Nur der getrennte Workflow für abgeschlossene Factory-Läufe veröffentlicht, serialisiert pro PR, mit `actions: read`, `contents: read` und `pull-requests: write`. Sein einziger run-Schritt lädt das Skript per gh api vom festen Standardbranch-Commit github.sha in RUNNER_TEMP und startet es mit python3 -I. Kein Checkout, keine Installation und kein Cache. Nur der Skriptschritt erhält das Schreib-Token. Keine weiteren Secrets, keine Prüfdatei und kein Schreib-Token in Dossier, Kommentar oder Artefakten.

## T1-09 · Herkunft und PR

- **Ziel** — Nur aktuelle, eindeutig zugeordnete interne PRs beschreiben.
- **Vorbedingung** — Abgeschlossener Lauf von `.github/workflows/factory.yml` für `pull_request`, internes Head-Repository, genau PR 42, passender Head-SHA.
- **Schritte** — Mit `success` und `failure` veröffentlichen. Separat Pfad, Ereignis, Status, Schlussfolgerung, Head-Repository (Fork), fehlende, leere und mehrdeutige PR-Zuordnung variieren. Beim abschließenden PR-Abruf geschlossenen PR, Fork, abweichenden SHA und API-Fehler simulieren.
- **Erwartung** — Nur die beiden gültigen Varianten schreiben, jeweils unmittelbar nach GET des offenen internen PR mit aktuellem SHA. Fremde Zielangaben im Kommentar haben keinen Einfluss. Jeder ungültige Kontext und jeder API-Fehler führt zu Fehlerstatus und bereinigter Meldung ohne Schreibversuch.

## T1-10 · Artefaktauswahl

- **Ziel** — Nur das Artefakt des richtigen Laufs und Versuchs lesen.
- **Vorbedingung** — Der auslösende Lauf enthält mehrere Versuche mit verschiedenen Artefakt-IDs. GitHub liefert UTC-Zeitstempel mit Z für `workflow_run.run_started_at`, `workflow_run.updated_at` aus dem abgeschlossenen Ereignis und `artifact.created_at`.
- **Schritte** — Einen eindeutigen gültigen Treffer, fehlende, abgelaufene und doppelte Treffer sowie API-Fehler bei Liste und Download simulieren. Artefakt mit richtigem Namen jeweils eine Sekunde vor, genau bei und eine Sekunde nach Beginn des Versuchs bereitstellen. Den exakten Abschlusszeitpunkt prüfen. Im isolierten Negativfall enthält die Liste genau ein korrekt benanntes, nicht abgelaufenes und ansonsten gültiges Artefakt aus einem späteren Versuch. Sein `created_at` liegt exakt eine Sekunde nach `updated_at` des abgeschlossenen Ereignisses. Fehlende und ungültige Zeitstempel sowie ein invertiertes Intervall simulieren.
- **Erwartung** — Nur der eindeutige gültige Treffer mit `run_started_at <= created_at <= updated_at` führt über die Liste der Run-ID und den ZIP-Download seiner ID zum Schreiben. Sonst Fehlerstatus und bereinigte Meldung ohne Schreibversuch. Bei Artefakten außerhalb des Intervalls, fehlenden, ungültigen oder vertauschten Zeitgrenzen kein Download. Im isolierten Negativfall genau ein GET der Artefaktliste, keine weitere Run-API-Abfrage, Fehlerstatus und kein Schreibversuch.

## T1-11 · ZIP und Text

- **Ziel** — Ausschließlich gültigen Text aus dem Speicher übernehmen.
- **Vorbedingung** — ZIP mit genau einer regulären Datei `dossier-kommentar.md` in UTF-8 und exakter erster Markerzeile.
- **Schritte** — Gültige Grenzwerte und Überschreitungen für 1 MiB ZIP (Metadaten `size_in_bytes` sowie tatsächliche Länge), 256 KiB Text und 65.536 Zeichen prüfen, soweit mit dem Marker vereinbar. Defektes ZIP, Zusatzdatei, Pfadwechsel, Symlink, ungültiges UTF-8 und falschen Marker einzeln einspielen. Bei Stored und Deflate jeweils nur CRC, komprimierte oder unkomprimierte Größe, Methode oder Flags im lokalen Header gegenüber dem Zentralverzeichnis verändern. Zusätzlich Archiv mit zu kleiner deklarierter Länge in beiden Headern und gültiger CRC des Präfixes prüfen. Als Kontrollen reguläre sowie im Streaming-Verfahren erzeugte Archive mit Datendeskriptor und lokalen Platzhaltern verwenden. Separat im Datendeskriptor jeweils nur CRC, komprimierte Größe oder unkomprimierte Größe ändern.
- **Erwartung** — Nur gültige Archive einschließlich zulässiger Datendeskriptoren führen zum Schreiben nach T1-13. Jeder Widerspruch einschließlich eines abweichenden Datendeskriptors führt zum Fehlerstatus mit bereinigter Meldung ohne Schreibversuch. Die Größenprüfung vor dem Öffnen oder Dekomprimieren des Eintrags separat instrumentieren. Bei übergroßem size_in_bytes kein Download. Separat bei zulässigen Metadaten und mehr als 1 MiB tatsächlichen Daten nach dem Download abbrechen. Alle ungültigen Varianten einschließlich beschädigtem ZIP und ungültigem UTF-8 führen zu Fehlerstatus und verständlicher bereinigter Meldung ohne Schreibversuch. Keine Extraktion auf Platte oder Ausführung fremder Dateien.

## T1-12 · Sichere Protokollierung

- **Ziel** — Erfolg nachvollziehen und fremde Ausgaben unterdrücken.
- **Vorbedingung** — Jeder API-Zugriff einschließlich erfolgreicher Artefaktlisten-, PR-, Kommentar- und Schreibabfragen erhält voneinander unabhängige Testwerte in Antwort und stderr. Leere Listen bleiben leer.
- **Schritte** — T1-02, T1-04, T1-06, T1-07 und die API-Fehler aus T1-09 und T1-10 mit diesen Daten ausführen und beide Ausgabekanäle sowie die JSON-Nutzlast prüfen.
- **Erwartung** — Erfolgreiche Schreibvorgänge nennen Methode, PR und Kommentar-ID. Weder Rohdaten, fremde Meldungen, Kommentartext noch Token erscheinen in der Ausgabe. Im Schreibaufruf steht nur der vorgesehene Kommentar im JSON-Feld `body`.

## T1-13 · Sichere Darstellung

- **Ziel** — Herkunft sichtbar machen und aktive fremde Inhalte verhindern.
- **Vorbedingung** — Laufnummer 11, Versuch 2, Run-ID 99 und verifizierter SHA. Eingabe mit vorgetäuschter Freigabe, Links, Backticks, Erwähnung und falscher Version. Zusätzlich Grenzfall mit 65.536 Zeichen.
- **Schritte** — Veröffentlichen und den dekodierten Kommentar einschließlich der Begrenzungen prüfen.
- **Erwartung** — Exakte Markerzeile, dann exakt `<!-- factory-run: 11:2 -->`. Der vertrauenswürdige Hinweis nennt SHA, Run-ID und fehlende Freigabewirkung. Erst danach folgt der Fremdtext ohne erste Markerzeile in einem geschlossenen Markdown-Codeblock. Backticks und @ sind neutralisiert. Keine aktiven Links, Erwähnungen oder fremdes Markdown. Der fertige Kommentar bleibt inklusive Hinweis und Abschluss bei höchstens 65.536 Zeichen, bei Bedarf durch Kürzung des Fremdtexts.

## T1-14 · Aktualitätsordnung

- **Ziel** — Ein verspäteter Lauf darf kein neueres Dossier ersetzen.
- **Vorbedingung** — Derselbe Head-SHA, laufende Version (11, 2). Der vorhandene Kommentar enthält nacheinander keine Version, (9, 9), (10, 9), (11, 1), (11, 2) mit geändertem Inhalt, (11, 3), (11, 10) oder (12, 1).
- **Schritte** — Jeden Fall separat ausführen und API-Aufrufe prüfen. Zusätzlich mit `<!-- factory-run` beginnende zweite Zeilen mit unvollständiger Syntax, nichtnumerischen, negativen oder Nullwerten für beide Komponenten prüfen. Auch positive Werte mit führenden Nullen wie `011:2` und `11:02` sind beschädigte Versionszeilen.
- **Erwartung** — Alte und unversionierte Kommentare werden per PATCH aktualisiert. Bei gleicher Version (11, 2) aktualisiert genau ein PATCH die vorhandene ID mit dem neuen Inhalt. Die Meldung „neuere Version“ bleibt aus. Der Vergleich erfolgt numerisch. Bei höherem vorhandenem Tupel endet der Lauf erfolgreich ohne Schreibversuch mit bereinigter Meldung „neuere Version“ ohne Erfolgsmeldung für POST oder PATCH. Bei beschädigter Versionszeile Fehlerstatus, verständliche bereinigte Meldung und kein Schreibversuch.

## T1-15 · Skriptdownload

- **Ziel** — Nur einen erfolgreich geladenen Publisher starten.
- **Vorbedingung** — Tatsächlicher Shell-Schritt aus dem Publisher-Workflow. Isolierte Umgebung mit GITHUB_SHA, GITHUB_REPOSITORY, Test-Token, RUNNER_TEMP und ausschließlich lokalen Test-Dummies für gh und python3 im PATH.
- **Schritte** — Erfolg und zwei Downloadfehler mit jeweils unterschiedlichen Werten in stdout und stderr simulieren. Aufrufe und beide Ausgabekanäle erfassen.
- **Erwartung** — Nur GET des Skripts vom festgelegten Commit mit `Accept: application/vnd.github.raw+json`. Nur bei Erfolg startet python3 mit -I und der Datei in RUNNER_TEMP. Beim Start muss die Datei existieren und dem eindeutigen Skriptinhalt des gh-Dummys einschließlich aller Zeilenumbrüche bytegenau entsprechen. Bei beiden Fehlern identische bereinigte Fehlermeldung, Fehlerstatus, kein Interpreterstart und kein Schreibversuch. Weder fremde Testwerte noch Token im Log.

## T1-16 · Warteschlange

- **Ziel** — Ein verspäteter Lauf verdrängt keine neuere wartende Veröffentlichung.
- **Vorbedingung** — Drei Läufe für denselben PR und SHA. Lauf 10 läuft, 12 wartet, danach trifft 11 ein.
- **Schritte** — Concurrency-Gruppe und Warteschlangenstrategie im Workflow prüfen. Die drei Veröffentlichungen in der Reihenfolge 10, 12, 11 gegen denselben simulierten Kommentar ausführen.
- **Erwartung** — Gruppe je PR mit `queue: max` ohne Abbruch laufender Veröffentlichungen. Lauf 10 legt den Kommentar an, 12 aktualisiert ihn. Lauf 11 überspringt das Schreiben. Die sichtbare Version bleibt 12.

## T1-17 · Fehler vor Überspringen

- **Ziel** — Ein neuerer Kommentar kann keinen Fehler verdecken.
- **Vorbedingung** — Lauf (11, 2), vorhandener Kommentar (12, 1).
- **Schritte** — Nacheinander ungültigen Kontext, beschädigtes ZIP, mehrere Treffer, veralteten PR-Head und fehlgeschlagenen abschließenden PR-Abruf simulieren. Einen gültigen Kontrolllauf ausführen.
- **Erwartung** — Jeder Fehler führt zu Exitcode ungleich null, bereinigter Fehlermeldung ohne „neuere Version“ und keinem Schreibversuch. Nur im Kontrolllauf nach erfolgreicher Kontext-, Artefakt- und Kommentarprüfung sowie abschließendem PR-GET endet der Schritt mit Exitcode null und „neuere Version“ ohne Schreibversuch.

## T1-18 · Seitenabruf und Stabilität

- **Ziel** — Den Speicherbedarf auf einzelne Seiten begrenzen und Änderungen während der Suche erkennen. Die technische Abrufstrategie separat von der fachlichen Kommentarauswahl prüfen.
- **Vorbedingung** — Unveränderte Listen mit null, 100 und mehreren hundert Kommentaren. Im Änderungsfall folgen auf 100 fremde Kommentare die Dossier-ID 101 und nach Abruf von Seite eins die Löschung der ID 1.
- **Schritte** — Zwei vollständige Durchläufe über nummerierte Seiten mit `per_page=100` ab Seite 1 bis jeweils zur ersten leeren Seite prüfen. Im Änderungsfall ist Seite zwei bereits leer und ID 101 erst beim erneuten Abruf auf Seite eins sichtbar. Zusätzlich Reihenfolge, einzelne IDs, Treffer oder Version isoliert zwischen den Durchläufen ändern. Ohne Treffer die ID-Folgen `[1, 234]` und `[12, 34]` vergleichen, deren Dezimaldarstellung ohne Trennzeichen übereinstimmt. Unabhängig davon bei konstanter Seitengröße und wachsender Seitenzahl gleichzeitig gehaltene Kommentardaten instrumentieren.
- **Erwartung** — Kein Sammeln aller Seiten mit `--paginate` oder `--slurp`. Vor dem abschließenden PR-GET müssen die fortlaufend berechneten SHA-256-Werte der IDs in Empfangsreihenfolge ohne Sortierung sowie Treffer und Version übereinstimmen. Bei jeder Abweichung oder jedem Lesefehler Fehlerstatus mit bereinigter Meldung ohne Schreibversuch. Nur bei stabilem Ergebnis folgt die PR-Prüfung. Auch die unterschiedlich abgegrenzten ID-Folgen müssen vor dem PR-GET zum Abbruch führen. Die Zahl gleichzeitig gehaltener Kommentardaten bleibt unabhängig von der Seitenzahl begrenzt.

## T1-19 · Fehlerphasen

- **Ziel** — Den betroffenen Verarbeitungsschritt ohne fremde Daten erkennen.
- **Vorbedingung** — Fehlende Ereignisfelder, ungültiges API-JSON, beschädigtes ZIP und ungültiges UTF-8 jeweils einzeln.
- **Schritte** — Jede Fehlerphase mit unterschiedlichen Eingabewerten auslösen und Ausgaben vergleichen. Ungültiges API-JSON sowohl beim Lesen als auch nach POST und PATCH nach T1-07 prüfen.
- **Erwartung** — Immer Fehlerstatus. Bei vorgelagerten Fehlern einschließlich ungültiger Leseantwort kein Schreibversuch. Bei ungültiger Schreibantwort genau ein Schreibversuch ohne Wiederholung und ohne Erfolgsmeldung. Die bereinigten Meldungen sind je Phase konstant und benennen eindeutig Ereignis, API-JSON, ZIP oder UTF-8.
