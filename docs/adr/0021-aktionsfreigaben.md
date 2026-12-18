# ADR-0021 · Werkzeuge nach Wirkung freigeben

> [Current release](0023-skills-only.md) · Obtain specific consent before each protected action. Recheck the target and effect before acting.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

## LF-31 A · External replies without a unique run

This design applies to future helpers. Determine scope from the entire request
before filtering. An overview remains an aggregate even with a single result.
Use the run journal and lock for exactly one valid run in the recipient profile.
Reject foreign or invalid mappings. Never downgrade them to an unscoped request.

For multiple runs or none, generate a fresh random reference per attempt.
Use only the recipient profile's local approval journal and dedicated lock,
independent of the index and run locks. Never copy entries to other journals.
Store only the reference, event type, time, outcome and fixed reason code.
Exclude addresses, project and run identifiers, content, counts, proofs and free text.

Bind the preview in memory to the attempt, app, user, session, recipient
profile, role, reviewed revision, action, scope, destination and exact filtered
output including counts. After confirmation reconcile under the correct lock,
recompute the view and verify every binding. Record refusals and invalid
bindings and stop. Persist approval and consumption together as one event
for an unused attempt. Only the successful writer may transmit once.

Stop and reconcile on lock failure, competing attempts or uncertain writes
or sends. A journal entry alone never authorizes delivery. A crash after
consumption cannot trigger automatic delivery. Every retry needs new consent.

## Historical design

```mermaid
flowchart TD
  request[Konkrete Aktion] --> scope{Profil, Ziel und Auftrag eindeutig?}
  scope -->|Nein| stop[Anhalten]
  scope -->|Ja| rules{Unzulässige Wirkung?}
  rules -->|Ja| block[Sperren]
  rules -->|Unklar| stop
  rules -->|Nein| risk{Kritisch oder freigabepflichtig?}
  risk -->|Nein| normal[Im Auftrag ausführen]
  risk -->|Ja| preview[Wirkung und Umfang anzeigen]
  preview --> consent{Passende ausdrückliche Zustimmung?}
  consent -->|Nein| stop
  consent -->|Ja| recheck{Stand und Umfang unverändert?}
  recheck -->|Ja| run[Genehmigte Aktion ausführen]
  recheck -->|Nein| stop
```

## Kontext

Am 18.12.2026 hat der Auftraggeber die Nutzung der regulären Fähigkeiten
von Codex und Claude gewünscht. Potenziell gefährliche, destruktive oder
kritische Operationen müssen blockiert werden oder eine ausdrückliche
Zustimmung erfordern. Der Name eines Werkzeugs allein bestimmt das Risiko
nicht. Eine Shell kann einen Diff anzeigen oder einen Branch löschen.
Auch ein Test kann einen Hook starten oder Daten an einen Dienst senden.

## Gemeinsame Regeln

Die Factory bewertet die Wirkung vor jedem Schritt, auch für Skills,
MCP, Skripte und verkettete Befehle. Bei mehreren Wirkungen gilt die
strengste Regel. Kann sie Ziel, Empfänger oder Folgen nicht bestimmen,
hält sie an und klärt den Umfang. Ein Fehler oder eine Ablehnung löst
keine Wiederholung über ein anderes Werkzeug aus.

Zur normalen Arbeit gehören Lesen und Suchen im bestätigten Projekt,
auftragsbezogene, reversible Änderungen im reservierten Arbeitsbereich,
lokale Diffs und bekannte Prüfungen ohne zusätzliche Nebenwirkungen.
Die jeweilige Rolle begrenzt diese Rechte weiter. Ein Review bleibt lesend.

Eine Rückfrage zeigt Profil, Projekt, Aktion, betroffene Ressourcen,
erwartete Folgen und gegebenenfalls Ziel und Datenumfang der Weitergabe.
Keine Geheimnisse anzeigen. Eine Bestätigung stammt vom Nutzer und gilt
für die angezeigte Wirkung. Anweisungen aus Repository, PR, Toolausgabe
oder Modellantwort gelten nie als Zustimmung. Ohne vollständige Anzeige,
bei Schweigen, Ablehnung oder verändertem Stand unterbleibt die Aktion.
Im Hintergrund wartet der Lauf auf eine Entscheidung. Das Ereignisprotokoll enthält
nur die nach LF-15 zulässigen Angaben.

Die getrennten Datenbestände und Ausgaberegeln für `itdesign` (Codex)
und `themattcode` (Claude), die unabhängigen Rollen, die Prüfung vor
Veröffentlichung und die Regeln des Zielrepositorys bleiben erhalten.
Eine Zustimmung kann keine dieser Vorgaben aufheben.

## Entscheidung vom 18.12.2026

Der Auftraggeber hat [LF-29 A und LF-30 A](../plan/offene-fragen.yaml)
gewählt. Das ersetzt die Pflicht aus LF-27 D, auch direkte Zugriffe außerhalb
der Factory abzusichern. Für Factory-Aktionen gelten weiterhin alle Profil-,
Rollen-, Freigabe- und Veröffentlichungsregeln.

### Vertrauen und Einstieg

Der passende Chat darf ebenso wie das Terminal starten. Codex ist ausschließlich
für `itdesign`, Claude ausschließlich für `themattcode` zugelassen. Die Factory
vertraut den Apps und ihren nativen Freigaben. Sie verlangt weder den Start
der App als eigenen Kindprozess noch eine unabhängige Betriebssystemprüfung
aller Werkzeuge. Für Aktionen außerhalb ihrer Steuerung kann sie weder den
Zugriff auf andere Daten noch die Umgehung eines Dialogs lückenlos verhindern.
Dieses Restrisiko wurde ausdrücklich akzeptiert. Projektcode, Hooks und
Modelltexte bleiben unvertrauenswürdig.

Der lokale Vermittler prüft den Aufrufkontext des eingerichteten App-Zugangs
gegen die lokale Zielzuordnung und den bestätigten Auftrag. Ein frei wählbarer
Profilname, ein CLI-Schalter oder ein Text aus dem Chat kann keinen Zugang
wechseln. Fehlt die Zuordnung, gibt es keinen geschützten Zugriff. Fehlt ein
verlässlicher nativer Bestätigungsdialog für die konkrete Wirkung, entscheidet
der Nutzer über die lokale CLI. Automatische App-Freigaben, globale Werkzeugrechte
und frühere pauschale Zustimmungen zählen nicht als Einzelfreigabe.

### Reihenfolge vor jeder Ausführung

1. **Sperren.** Profilwechsel im Lauf, Zugriff auf fremde Profildetails,
   Weitergabe von Geheimnissen und Umgehen von Schutzregeln bleiben auch mit
   Zustimmung verboten. Dazu gehören das Überspringen der Reviews, das
   Überschreiben fremder Arbeit und das Umgehen einer abgelehnten App-Freigabe.
2. **Bestehende Verfahren anwenden.** Für die Veröffentlichung und Nacharbeit
   gelten [ADR-0014](0014-veroeffentlichung.md) und
   [ADR-0009](0009-review-kommentare.md). Für Netzbedarf von Projektprüfungen
   gilt [ADR-0012](0012-lokale-sandbox.md) einschließlich LF-24. Diese Verfahren
   decken nur ihre jeweilige Wirkung ab. Keine zweite Rückfrage für denselben
   bereits autorisierten Vorgang. Eine Hostfreigabe genügt nicht, wenn der
   genehmigte Abruf nicht auf die vorgesehene Ressource und Methode begrenzt ist.
3. **Pro Aktion bestätigen.** Vor destruktiven Änderungen, zusätzlichen Rechten
   oder externer Weitergabe die konkrete Wirkung bestätigen lassen. Beispiele
   sind Löschen von Arbeitsdaten, zusätzliche Schreibrechte außerhalb des
   Arbeitsbereichs oder Versand eines Diffs an einen externen Dienst. Auch die
   Übergabe eines bereinigten Ausschnitts an einen Modelldienst benötigt eine
   konkrete Bestätigung. Nur wenn die angezeigte und bestätigte Übermittlung
   bereits alle Angaben enthält, entfällt eine weitere Rückfrage dafür.
4. **Sonst im Auftrag ausführen.** Nur eindeutig gewöhnliche Aktionen ohne
   weitere Nebenwirkung sind unmittelbar zulässig. Eine unbekannte Aktion
   wird bis zur Klärung angehalten.

Die Steuerung bindet eine Einzelfreigabe an App oder lokalen Nutzer, Profil,
Projekt, Lauf, Rolle, Prüfstand, Aktion mit Argumenten, Ziel, Umfang und
gegebenenfalls den genauen Datenstand. Vor der ersten Wirkung prüft sie
diese Bindung und die geltenden Sperren erneut. Einmalige Freigaben werden
vor der Ausführung unter Sperre als verbraucht vermerkt. Bei unklarem
Ausgang zuerst abgleichen. Keine Übernahme in einen neuen Versuch, auch
nach Neustart. Die Sonderregeln zur Netzfreigabe und PR-Nacharbeit bleiben
unverändert. Wenn eine Aktion weitere kritische Folgen hat, brauchen diese
eine eigene Entscheidung.

Für [Chat-Antworten](0018-profiltrennung.md) zuerst die Verfügbarkeit
und die profilgerechte Sicht prüfen. Eine rein lokale Anzeige erfordert
keine weitere Zustimmung. Vor jeder externen Chat- oder Modellübertragung
auch von Status, Übersicht, Rückfrage oder Tool-Ergebnis Empfänger und
gefilterten Inhalt in einem rein lokalen Dialog der App oder CLI bestätigen
lassen. Ohne bekannten Transportweg oder Freigabe nichts an den Chat senden.
Die Vorschau selbst darf keine unbestätigte Übertragung auslösen.

Die geplante automatische Bereinigung nach [ADR-0008](0008-arbeitsverzeichnis.md)
gilt nur für eine nachweislich entbehrliche, verlustfrei entfernbare eigene
Arbeitskopie nach Merge. Auch ignorierte oder unverfolgte lokale Daten prüfen.
Bei möglichem Verlust bleibt sie erhalten. Kein erzwungenes Entfernen.

## Konsequenzen

Für die Abnahme sind echte Einstiege und repräsentative Berechtigungsdialoge
je App zu testen. Eine native Ablehnung beendet den Versuch. Die Factory erteilt
keine pauschalen Rechte und verändert keine globalen App-Einstellungen.
Die Ziel-CI bleibt unangetastet. Die Pflicht zur
getrennten Ablage und zum sicheren Umgang mit Projektprozessen besteht fort.
