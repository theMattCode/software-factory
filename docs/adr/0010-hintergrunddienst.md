# ADR-0010 · Lokaler Hintergrunddienst für Review-Kommentare und Merges

> [Current release](0023-skills-only.md) · Remove the background service, automatic polling and system notifications.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  chat[Gebundene App] -->|Geprüfte Anfrage| cli[Lokale Steuerung]
  terminal[Terminal] --> cli
  cli -->|Explizit starten| service[Lokaler Hintergrunddienst]
  cli -->|Explizit stoppen| stopped[Dienst beendet]
  service --> list[Lokal erfasste Factory-PRs]
  list --> status{Status des zugehörigen PR auf GitHub}
  status -->|Offen| review[Neue Kommentare gemäß Profil bearbeiten]
  review -->|Entscheidung erforderlich| pending[Offene Entscheidung lokal vormerken]
  pending -->|Nur Anzahl| notify[Native Systembenachrichtigung]
  pending -->|Auf Abruf| overview[Gemeinsame Übersicht in CLI, Codex und Claude]
  status -->|Schließung bestätigt| expire[Offene Vorschläge dieses PRs entwerten]
  expire -->|Mit Merge| safe{Auftrag erfolgreich und eigener Worktree sauber und frei?}
  safe -->|Ja| loss{Verlustfreiheit auch für ignorierte und unverfolgte Daten belegt?}
  loss -->|Ja| remove[Nur zugehörigen Worktree entfernen]
  loss -->|Nein oder unklar| keep
  safe -->|Nein oder unklar| keep[Worktree behalten]
  expire -->|Ohne Merge| closed[Geschlossen, Worktree behalten]
  closed -->|Wiederöffnung desselben PRs bestätigt| review
  status -->|Abfrage fehlgeschlagen| retry[Unverändert lassen und später erneut prüfen]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-11, LF-12 und LF-18](../plan/offene-fragen.yaml).

## Betrieb

Der Nutzer startet und stoppt den lokalen Dienst im Terminal oder per Chat
in Codex oder Claude. Beide [Skills](0006-cli-und-skills.md) bedienen dafür
dieselbe lokal gestartete Steuerung gemäß [ADR-0019](0019-vermittler.md). Ein erneuter Start bei laufendem Dienst erzeugt keine zweite
Instanz. Der Dienst fragt regelmäßig den Status der von der Factory erstellten
Pull Requests ab. Er läuft nach dem Schließen des Chats oder Terminals weiter.

Nach einem Stopp oder Rechnerneustart bleibt der Dienst bis zum ausdrücklichen
Start beendet. Weder die Anmeldung noch ein gewöhnlicher CLI- oder Chat-Aufruf
startet ihn. Die [automatische Wiederaufnahme](0013-wiederaufnahme.md)
unterbrochener Aufträge richtet keinen Autostart für den Dienst ein.

Nach einer Unterbrechung prüft er die lokal erfassten PRs erneut, einschließlich
zwischenzeitlich gemergter PRs. Dafür benötigt das Zielrepository weder einen
Webhook noch einen zusätzlichen CI-Workflow.

## Nacharbeit und Bereinigung

Für offene PRs gilt [ADR-0009](0009-review-kommentare.md). Im Profil `itdesign`
wartet die Umsetzung auf die ausdrückliche Entscheidung des Nutzers. Im
Profil `themattcode` bearbeitet die Factory begründete Hinweise selbstständig.
Vor einer Nacharbeit prüft sie erneut, ob der PR noch offen ist.

Der Dienst ordnet jeden Status anhand von Zielrepository und PR-Nummer zu.
Bei bestätigter Schließung mit oder ohne Merge entwertet der Dienst jeden
offenen Vorschlag dieses PRs. Die Laufakte belegt die Entwertung je Vorschlag
für das zugehörige Zielrepository und den PR. Wiederholte Abgleiche und
Neustarts erhalten diesen Nachweis. Die Vorschläge verschwinden aus den
offenen Entscheidungen und ihren Zählern. Andere PRs bleiben unberührt.
Bei fehlgeschlagener Statusabfrage bleiben die Vorschläge bis zum Abgleich
vorgemerkt und die Umsetzung gesperrt.

Eine bestätigte Entwertung bleibt auch nach Wiederöffnung mit unverändertem
Head wirksam. Der Dienst bewertet neue oder geänderte Hinweise nach
[ADR-0009](0009-review-kommentare.md). Ein neuer Vorschlag erfordert eine
eigene Entscheidung. Eine Antwort auf den alten Vorschlag kann weder den
neuen freigeben noch Nacharbeit oder Veröffentlichung auslösen.

Für die Entfernung gelten alle Bedingungen aus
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

Die lokale CLI zeigt dem Nutzer alle offenen Entscheidungen mit Zielprojekt,
PR, Befund, Änderungsvorschlag und Begründung. Die Skills verwenden dieselbe
Übersicht und erhalten [nach Profil gefilterte Angaben](0018-profiltrennung.md). Das Schließen der Benachrichtigung gilt
weder als Zustimmung noch als Ablehnung.

## Abnahme

Bei zwei offenen Vorschlägen aus unterschiedlichen Projekten enthält die
Systembenachrichtigung nur den allgemeinen Hinweis mit der Gesamtzahl. Bei
deaktivierten oder fehlgeschlagenen Benachrichtigungen bleiben beide Vorschläge
lokal abrufbar. Nach einer Entscheidung in der CLI zeigt jeder Skill den
verbleibenden Vorschlag je nach Profil als Detail oder als Anzahl.

Bei geschlossenem Chat wird ein Änderungsvorschlag für `itdesign` vorgemerkt,
ohne Projektdateien zu verändern. Wird der PR während einer Offline-Phase
gemergt, prüft der Dienst nach Wiederaufnahme die Bereinigung. Er setzt keinen
ausstehenden Vorschlag mehr um. Der ursprüngliche Checkout und Worktrees
fehlgeschlagener Aufträge bleiben erhalten.
