# ADR-0010 · Lokaler Hintergrunddienst für Review-Kommentare und Merges

```mermaid
flowchart TD
  service[Lokaler Hintergrunddienst] --> list[Lokal erfasste Factory-PRs]
  list --> status{Status des zugehörigen PR auf GitHub}
  status -->|Offen| review[Neue Kommentare gemäß Profil bearbeiten]
  review -->|Entscheidung erforderlich| pending[Offene Entscheidung lokal vormerken]
  pending -->|Nur Anzahl| notify[Native Systembenachrichtigung]
  pending -->|Auf Abruf| overview[Gemeinsame Übersicht in CLI, Codex und Claude]
  status -->|Merge bestätigt| safe{Auftrag erfolgreich und eigener Worktree sauber und frei?}
  safe -->|Ja| remove[Nur zugehörigen Worktree entfernen]
  safe -->|Nein oder unklar| keep[Worktree behalten]
  status -->|Ohne Merge geschlossen| keep
  status -->|Abfrage fehlgeschlagen| retry[Unverändert lassen und später erneut prüfen]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-11 und LF-12](../plan/offene-fragen.yaml).

## Betrieb

Ein lokaler Dienst fragt regelmäßig den Status der von der Factory erstellten
Pull Requests ab. Er arbeitet unabhängig von offenen Chats und Terminals.
Nach einer Unterbrechung prüft er die lokal erfassten PRs erneut, einschließlich
zwischenzeitlich gemergter PRs. Dafür benötigt das Zielrepository weder einen
Webhook noch einen zusätzlichen CI-Workflow.

## Nacharbeit und Bereinigung

Für offene PRs gilt [ADR-0009](0009-review-kommentare.md). Im Firmenprofil
wartet die Umsetzung auf die ausdrückliche Entscheidung des Nutzers. Im
privaten Profil bearbeitet die Factory begründete Hinweise selbstständig.
Vor einer Nacharbeit prüft sie erneut, ob der PR noch offen ist.

Der Dienst ordnet den Merge anhand von Zielrepository und PR-Nummer dem
lokalen Auftrag zu. Für die Entfernung gelten alle Bedingungen aus
[ADR-0008](0008-arbeitsverzeichnis.md). Ein fehlender Branch, ein geschlossener
PR ohne Merge oder ein API-Fehler gelten nicht als Merge-Nachweis. Bereits
abgeschlossene Bereinigungen werden bei erneuter Abfrage nicht wiederholt.

## Benachrichtigungen und Übersicht

Wenn eine neue Entscheidung ansteht, merkt der Dienst sie lokal vor. Für die
native Systembenachrichtigung verwendet er ausschließlich den Namen der
Factory, einen festen Hinweistext und die Anzahl offener Entscheidungen.
Projektnamen, PR-Nummern, Links, Pfade, Personen und Kommentartexte bleiben
auch in der Vorschau auf dem Sperrbildschirm verborgen.

> **Software Factory**
>
> Zwei Vorschläge warten auf deine Entscheidung.

Die [CLI und die Skills für Codex und Claude](0006-cli-und-skills.md) zeigen
auf Abruf dieselben offenen Entscheidungen mit Zielprojekt, PR, Befund,
Änderungsvorschlag und Begründung. Das Schließen der Benachrichtigung gilt
weder als Zustimmung noch als Ablehnung.

## Abnahme

Bei zwei offenen Vorschlägen aus unterschiedlichen Projekten enthält die
Systembenachrichtigung nur den allgemeinen Hinweis mit der Gesamtzahl. Bei
deaktivierten oder fehlgeschlagenen Benachrichtigungen bleiben beide Vorschläge
über alle drei Einstiege abrufbar. Nach einer Entscheidung in der CLI zeigt
auch die nächste Abfrage über beide Skills nur den noch offenen Vorschlag.

Bei geschlossenem Chat wird ein geschäftlicher Änderungsvorschlag vorgemerkt,
ohne Projektdateien zu verändern. Wird der PR während einer Offline-Phase
gemergt, prüft der Dienst nach Wiederaufnahme die Bereinigung. Er setzt keinen
ausstehenden Vorschlag mehr um. Der ursprüngliche Checkout und Worktrees
fehlgeschlagener Aufträge bleiben erhalten.
