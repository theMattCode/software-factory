---
ebene: 2
status: ready
---
```mermaid
flowchart LR
  factory[Factory im PR] -->|workflow_run completed| publish[Publisher vom Standardbranch]
  factory -->|Kommentar hochladen| artifact[(GitHub Actions Artefakt)]
  publish -->|gh api mit Run-ID| artifact
  artifact -->|ZIP als Daten| publish
  publish -->|gh api mit JSON über stdin| api[GitHub PR-Kommentare]
```

```mermaid
flowchart LR
  subgraph external [Nicht vertrauenswürdig]
    body[PR-Kommentare]
    pr[PR-Code] -.-> text[Dossiertext im ZIP]
  end
  subgraph trusted [Standardbranch - durchgezogene Pfeile zeigen Kontrollfluss]
    event[Ereignis prüfen] --> validate[Artefakt und Herkunft prüfen]
    validate --> format[Inaktiven Text erzeugen]
    format --> select[Zwei vollständige Kommentarsuchen vergleichen]
    select -->|identisch und eindeutig| current[PR-Head erneut prüfen]
    current --> compare{Version vergleichen}
    compare -->|älterer Eingang| skip[Erfolgreich überspringen]
    compare -->|zulässig| write[Schreiben im aktuellen PR]
    errors[Jeder Prüffehler] --> stop[Fehler ohne Schreibzugriff]
  end
  body -.->|Daten| select
  text -.->|Daten| validate
  token[Job-Token] -.->|GitHub-Lesezugriffe| validate
  token -.-> select
  token -.-> current
  token -.->|GitHub-Schreibrecht| write
```

# T1 · Veröffentlichung


Der Job liest alle Seiten von `repos/{owner}/{repo}/issues/{pr}/comments`.
Zum Anlegen dient POST auf dieselbe Ressource, zum Ändern PATCH auf
`repos/{owner}/{repo}/issues/comments/{id}`. Repository und PR stammen aus dem
Workflow-Kontext. Schreibvorgänge pro PR werden serialisiert.

Keine Shell-Auswertung von Text, keine Token im Log. Pro Lauf höchstens ein
Schreibversuch. API-Fehler beenden den Schritt mit einer Fehlermeldung.
Nach erfolgreichem Schreiben protokolliert der Schritt Methode, PR-Nummer und Kommentar-ID ohne Kommentartext oder Zugangsdaten.
Der vorhandene Artefakt-Upload mit `always()` bleibt erhalten.

[ADR-0002](../adr/0002-dossier-kommentar.md) legt die Auswahl fest.
Der vom API-Feld `user.login` gelieferte Autor muss `github-actions[bot]` sein.
Die erste Zeile muss ohne weitere Zeichen dem Marker entsprechen. Die Prüfung
identifiziert den Bot, einzelne Workflows desselben Bots kann sie nicht unterscheiden.

## Trennung gemäß [ADR-0003](../adr/0003-veroeffentlichung.md)

Der PR-Job lädt nur den Kommentar separat als `dossier-comment-${{ github.run_attempt }}`
mit einer Datei `dossier-kommentar.md` hoch. Bestehende Dossier-Artefakte bleiben erhalten.
`factory-publish.yml` reagiert auf `workflow_run.completed` von `factory`.
Nur der Publisher benötigt `actions: read`, `contents: read` und `pull-requests: write`.
Kein Checkout und keine Actions im privilegierten Job. Sein einziger statischer
Shell-Schritt lädt über gh api aus dem aktuellen Repository ausschließlich
factory/scripts/publish_dossier.py vom festen GITHUB_SHA des workflow_run-Kontexts
(Standardbranch) über die Contents-API mit Accept: application/vnd.github.raw+json als Rohdatei in RUNNER_TEMP. Nur bei Erfolg
startet er den Interpreter mit -I. Weder Artefakt noch PR legen diesen Pfad fest. Keine Installation oder Caches. Nur Python-Standardbibliothek
und gh. Nur der Skriptschritt erhält GH_TOKEN, keine weiteren Secrets.

`python3 -I "$RUNNER_TEMP/publish_dossier.py"` liest GITHUB_EVENT_PATH und
GITHUB_REPOSITORY. Quelle prüfen (Pfad .github/workflows/factory.yml, Ereignis
pull_request, success oder failure, gleiches Head-Repository). Nie PR-Nummer,
Repository, URL oder Code aus dem Artefakt übernehmen. PR-Nummer aus genau einem
Eintrag in workflow_run.pull_requests. Unmittelbar vor POST/PATCH offenen PR,
Head-Repository und Head-SHA gegen workflow_run.head_sha per GET prüfen.
Bei fehlender Zuordnung, Fork oder Abweichung keine Veröffentlichung.

Nur Artefakte der auslösenden Run-ID über gh api lesen. Genau ein nicht abgelaufener
Treffer für diesen Versuch. ZIP im Speicher lesen, keine Extraktion auf Platte.
Maximal 1 MiB Archiv und 256 KiB Text, nur die eine erwartete reguläre Datei,
UTF-8, gültiger Marker, maximal 65.536 Zeichen. Keine Ausgabe fremder Daten,
auch nicht über stderr. Begrenzte Laufzeit und keine eigenen Schreibwiederholungen.
Der Kommentar ist für PR-Leser bestimmt. Rohprotokolle der Agenten bleiben separat.
Der Checkbericht bleibt wie bisher vollständig im checks-Artefakt und mit den
ersten 15.000 Zeichen im Dossier. Im PR-Kommentar entfällt er ganz. Der erzeugte
Kommentartext wird inklusive Kürzungshinweis auf 60.000 Zeichen begrenzt.
Beim ZIP-Download vorab die von GitHub gemeldete Größe prüfen. Ausschließlich
GitHub-Endpunkte aus festem Repository und validierten numerischen IDs aufrufen.

Unter der PR-Serialisierung vor dem Schreiben das Paar aus positiver
`run_number` und `run_attempt` lexikografisch als Zahlen vergleichen.
Die zweite Zeile des Bot-Kommentars ist `<!-- factory-run: 11:2 -->`
für Laufnummer 11, Versuch 2. Ältere eingehende Paare ohne Schreiben überspringen.
Fehlende Versionszeile bei Altkommentaren ist zulässig, beschädigte Versionsangabe
führt zum Abbruch. Die Serialisierung darf laufende Publikationen nicht abbrechen.

Der Publisher erstellt nach Marker und Versionszeile selbst einen sichtbaren
Hinweis mit GitHub-Run-ID, Head-SHA und fehlender Freigabewirkung. Fremdtext
ohne erste Markerzeile ausschließlich als eingezäunten
Codeblock mit neutralisierten Backticks und @ darstellen. Kein aktives Markdown.
Bei Bedarf nur den Fremdtext kürzen, den Block immer schließen. Die Obergrenze
für den fertigen Kommentar beträgt 65.536 Zeichen.
API-Fehler beim Skriptdownload werden mit einer konstanten Meldung und ohne
Rohdaten gemeldet. Die vom PR erzeugte ZIP-Datei und Texte gelten immer als
nicht vertrauenswürdig. Der T1-Schutz gilt für den Veröffentlichungstoken.
Die bereits bestehenden separaten KI-Review-Jobs sind kein Teil dieser Änderung.

Die Concurrency-Gruppe pro PR verwendet [`queue: max`](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#concurrency).
Bis zu 100 wartende Veröffentlichungen bleiben erhalten. Bei voller Warteschlange
kann GitHub neue Läufe verwerfen. In diesem Fall ist ein erneuter Lauf nötig.
Nach Erwerb der Gruppe liest jeder Lauf die Kommentare neu. Bei höherer vorhandener
Version meldet er „neuere Version“ ohne externe Daten und endet erfolgreich.
Eine zweite Zeile mit Präfix `<!-- factory-run` muss exakt dem Versionsformat
entsprechen, beide Zahlen dezimal positiv ohne führende Nullen.

Artefaktnamen sind keine Herkunftsgarantie. Zusätzlich den von GitHub gemeldeten
Zeitpunkt `created_at` des Artefakts gegen das geschlossene Intervall von `workflow_run.run_started_at` bis
`workflow_run.updated_at` aus dem abgeschlossenen Ereignis prüfen. Die obere Grenze
ist der letzte Aktualisierungszeitpunkt aus diesem Ereignis, kein späterer API-Abruf.
UTC-Zeitpunkte vergleichen. Fehlende, ungültige, invertierte oder außerhalb
liegende Zeiten führen vor dem Download zum Fehler. Zeit und Name sind zusätzliche
Filter, kein kryptografischer Nachweis über den Erzeuger.
Auch innerhalb des Zeitfensters bleiben alle Inhalte nicht vertrauenswürdig.

Reihenfolge im serialisierten Job: Ereignis, Artefakt, Kommentare einschließlich
Versionssyntax, abschließender PR-Abruf, dann Versionsvergleich und gegebenenfalls
Schreibzugriff. Jeder Fehler hat Vorrang vor erfolgreichem Überspringen.

## Änderungen während der Kommentarsuche

Die Warteschlange serialisiert nur unsere Veröffentlichungen. Andere Beteiligte
können während der Suche Kommentare löschen oder ergänzen. Dadurch verschieben
sich Seiten. Vor jedem Schreibversuch liest der Publisher die Seiten zweimal
vollständig in GitHub-Reihenfolge, jeweils ab Seite 1 bis zur leeren Seite.
100 Kommentare pro Seite begrenzen die Anzahl der API-Aufrufe. Je Durchgang
genügen eine Seite im Speicher, ein fortlaufender SHA-256 über die eindeutig
getrennten Kommentar-IDs in Reihenfolge und der ausgewählte Treffer samt Version.
Bei unterschiedlichen ID-Folgen, Treffer-IDs oder Versionen, Mehrdeutigkeit oder
Lesefehlern endet der Lauf ohne Schreibzugriff mit Fehlerstatus. Danach folgt
weiterhin die abschließende PR-Prüfung. Die GitHub-API bietet hier keine atomare
Operation für Suche und Schreiben. Nach der letzten Prüfung bleibt ein Zeitfenster
für gleichzeitige Änderungen.

Für ZIP-Dateien müssen Methode und Flags im lokalen Header und im Zentralverzeichnis
übereinstimmen. CRC und beide Größen müssen mit den tatsächlichen Daten übereinstimmen.
Bei gesetztem Datendeskriptor sind lokale Platzhalter erlaubt. Fehler beim Lesen
von Ereignis, API-Antwort, ZIP oder UTF-8 werden anhand der Phase unterschieden,
ohne Inhalte oder fremde Fehlermeldungen auszugeben.
