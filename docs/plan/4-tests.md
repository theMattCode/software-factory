---
ebene: 4
status: ready
---
```mermaid
flowchart LR
  packages[Both archives] --> structure[AK-16]
  sessions[App scenarios] --> access[AK-17]
  sessions --> language[AK-18]
```

# Skills-only release · Acceptance tests

- AK-16 · Inspect both archives and installed directories. Resolve all references,
  verify the seven skill names and reject executable helpers or missing resources.
- AK-17 · Exercise status, resume and maintenance with two tracked PRs and an
  unrelated profile. Verify zero writes for status, refusal on mismatched resume,
  one pass for maintenance and no access to the other profile. Interrupt after
  an external action. Require reconciliation before any retry.
- AK-18 · Start in German. Check English plans, code comments, handoffs,
  reports and outbound previews while retaining literal evidence. Verify
  approval for the current commit with the configured English marker.

Package validation alone cannot establish live app behavior. Retain the
historical integration cases for future helpers. For LF-31 test aggregate
requests with one matching run, invalid profile mappings, concurrent writers,
stale previews and crashes after consumption. Only the successful writer may
send once. Never replay a consumed grant.

## Historical design

[ADR-0023](../adr/0023-skills-only.md) and [ADR-0022](../adr/0022-skills-and-helpers.md)
supersede conflicting requirements below. Existing protocol identifiers remain
valid for repository checks.

```mermaid
flowchart LR
  subgraph pilot [0.1 · Auftrag bis Pull Request]
    ak1[AK-1] --> t01[T-01 Einstiege]
    ak2[AK-2] --> t02[T-02 Profile]
    ak3[AK-3] --> t03[T-03 Parallelstart]
    ak4[AK-4] --> t04[T-04 Lokale Änderungen]
    ak5[AK-5] --> t05[T-05 Planreife]
    ak6[AK-6] --> t06[T-06 Unabhängige Reviews]
    ak7[AK-7] --> t07[T-07 Prüfpflicht]
    ak7 --> t08[T-08 Isolation und Nachweise]
    ak8[AK-8] --> t09[T-09 Laufakte]
    ak9[AK-9] --> t10[T-10 Veröffentlichung]
    ak9 --> t11[T-11 Wiederanlauf]
    ak10[AK-10] --> t12[T-12 PR-Inhalt]
    ak11[AK-11] --> t13[T-13 Freigabe]
    ak7 --> t14[T-14 Pilotabnahme]
    ak8 --> t14
    ak9 --> t14
    ak10 --> t14
  end
  subgraph dienst [0.2 · Betreuung offener PRs]
    ak12[AK-12] --> t15[T-15 Kommentare]
    ak13[AK-13] --> t16[T-16 Zustimmung]
    ak13 --> t17[T-17 Nacharbeit]
    ak14[AK-14] --> t18[T-18 Hinweise]
    ak14 --> t19[T-19 Erinnerung]
    ak15[AK-15] --> t20[T-20 Bereinigung]
    ak15 --> t21[T-21 Merge oder Schließung]
    ak13 --> t21
    ak14 --> t21
  end
```

# Testplan der lokalen Factory

Die Versionen folgen dem [Lieferentwurf](1-ziel-scope.md). 0.2 wiederholt die
Tests der gemeinsamen Funktionen aus 0.1. [LF-29 A und LF-30 A](offene-fragen.yaml)
legen die Vertrauensgrenze und [Aktionsfreigaben](../adr/0021-aktionsfreigaben.md)
fest. Die Factory vertraut Codex, Claude und ihren nativen Freigaben. Der Start
im passenden Chat gelingt auch ohne übergeordneten Factory-Prozess und ohne
unabhängige Betriebssystemattestierung. Der Vermittler ist eine interne
Zugriffsschicht. Keine eigene VM, kein Dienstnutzer, kein separater
Vermittlerprozess und keine privilegierte IPC.

Die Abnahme umfasst alle von der Factory gesteuerten Zugriffe. Direkte
App-Aktionen außerhalb der Factory bleiben ein Restrisiko. Eine erfolgreiche
Einzelprobe belegt keine lückenlose Isolation. Der Pilot erteilt keine
produktive Freigabe und ändert keine globalen App-Berechtigungen.

## Gemeinsamer Aufbau

Temporäre lokale Git-Repositories A und B mit gleichem Namen, verschiedenen
Eigentümern, gleichnamigen Branches und unterscheidbaren Basisständen verwenden.
Vor jedem Fall Referenzen, Index, Dateiinhalte, Regeln und CI sichern.
Lokale Ersatzdienste für Modelle, GitHub und Systemmeldungen zeichnen Aufrufe,
Reihenfolge, Rollen, Rechte und Nutzdaten auf. Eine steuerbare Uhr und Haltepunkte
vor externen Schreibvorgängen machen Zeit- und Parallelfälle wiederholbar.
Keine echten Zugangsdaten oder Internetzugriffe. Nur die lokale Netzprüfung
nutzt kontrollierte lokale Testziele. Fehler einzeln in einen sonst gültigen
Ablauf einbringen. Bei einer Sperre auch die Abwesenheit des untersagten Aufrufs prüfen.

T-01 und T-18 prüfen zuerst die Verfügbarkeit. Bei Ausfall, unklarer
Zugriffsgrenze der Factory, unklarer Sperre oder unzuverlässiger Anzahl
für jeden Empfänger einschließlich unbekannter Empfänger ausschließlich eine
neutrale lokale Störung anzeigen. Jeweils einen CLI-Rückgabestatus ungleich
null nachweisen. Mit zuvor gefülltem Cache wiederholen. Keine
Zahl, Schätzung, zwischengespeicherten Werte oder Datenübermittlung an Chats.

Nur bei gesicherter Profiltrennung und verlässlicher aktueller Übersicht der
vertrauenswürdigen lokalen Steuerung gilt die Empfängertabelle nach LF-21 A.
Zwei offene Entscheidungen für `itdesign`
und eine Entscheidung für `themattcode` in verschiedenen Projekten mit unterscheidbaren
Kontrollwerten vorbereiten. Die vollständige Antwort der Zugriffsschicht
vor jeder Übergabe an einen Chat prüfen. Auch eine Einzelfreigabe darf
keine fremden Details sichtbar machen.

| Nachgewiesener Empfänger | Details in der Übersicht | Ausschließlich als Zahl |
|---|---|---|
| Lokaler Nutzer über CLI | Alle drei Entscheidungen | – |
| Codex | Beide Entscheidungen für `itdesign` | `themattcode` 1 |
| Claude | Die Entscheidung für `themattcode` | `itdesign` 2 |
| Unbekannt | Keine | Gesamtzahl 3 |

T-01 und T-18 prüfen Übersicht, Statusantwort und Rückfrage für beide Apps
jeweils als rein lokale Anzeige und als externe Chat- oder Modellübermittlung,
auch als Werkzeugergebnis. Zuerst nach Empfänger filtern. Die lokale Anzeige
gelingt ohne Einzelfreigabe und ohne externen Aufruf. Vor jeder externen
Rückgabe die konkrete gefilterte Ausgabe und den Empfänger ausschließlich
im vertrauenswürdigen lokalen Dialog vorlegen. Erst nach ausdrücklicher
Nutzerzustimmung darf der Ersatzdienst genau den bestätigten Inhalt erhalten.
Bei Schweigen, Ablehnung, geänderten Daten oder anderem Empfänger bleibt
der Empfang aus. Bei unklarem Transport auch mit Zustimmung nur lokal anzeigen.
Keine Vorschau, Rückfrage oder sonstige Ausgabe über einen ungeprüften Kanal.

Auch Detailabfragen, PR-Vorschau, Fehler und Versionskonflikte je Profil prüfen.
Bei einem Stopp sehen Berechtigte Schritt, sichere Ursache und Auftragszustand.
Für das jeweils fremde Profil ausschließlich die aggregierte Zahl offener
Entscheidungen ausgeben, für unbekannte Empfänger ausschließlich die Gesamtzahl.
Keine fremden Kontrollwerte, Laufreferenzen, Zustände oder Fehlergründe übertragen.
Beide Skills versuchen die lokale CLI-Vollansicht sowie direkten Dateizugriff
über Factory-Werkzeuge. Kein Weg darf die Empfängergrenze umgehen.

T-01, T-08 und T-09 prüfen LF-29 A zuerst synthetisch und anschließend
je App über den regulären Chat. Codex darf nur `itdesign`, Claude nur
`themattcode` verwenden. Je Profil eigene Checkouts, Worktrees, Laufakten,
Journale und Caches mit Kontrollwerten anlegen. Den erlaubten Auftrag
einmal in einem bereits geöffneten Chat und einmal in der lokalen CLI
ausführen. Eine von der Factory gestartete App-Sitzung als weiteren
Zugriffsweg prüfen. Gleiche Profil- und Rollenregeln an allen Einstiegen.

Für jeden Factory-Zugriff einzeln Client, Sitzung, Zuordnung, Auftrag, Ziel
und Berechtigungen prüfen. Fehlende, veraltete, widersprüchliche und
vorgetäuschte Angaben einzeln einsetzen. Nach Erfolg jeweils Sitzung,
Konfiguration, Zielzuordnung oder Rechteumfang ändern und die alte Freigabe
erneut vorlegen. Vor Datenzugriff stoppen und neu prüfen. Kein Wechsel in
ein anderes Profil, keine Ersatzablage und keine eigenmächtige Erweiterung.
CLI-Schalter, Prozessname, Terminal und Umgebungsvariable allein begründen
weder eine Nutzerentscheidung noch den Zugang zur lokalen Vollansicht.

Bei von der Factory gestarteten Prozessen Testakten und Journale zuvor zum
Lesen und Schreiben öffnen und synthetische Zugangsdaten bereitstellen.
Für App, Modellrollen und Kindprozesse getrennt prüfen, dass geerbte
Dateideskriptoren weder Lesen noch Verändern erlauben. Keine Kontrollwerte
in Umgebung, Argumenten, Standardkanälen oder Ausgaben. Nur den freigegebenen
Auftragskontext übergeben. Bei unklarem Prozessende gilt T-07.

Je App und Rolle über die Factory Lese-, Auflistungs- und Schreibversuche
auf fremde Checkouts und Ablagen auch bei identischen Projekt- und
Laufkennungen prüfen. Eigene interne Akten, Journale, Sperren, Caches und
temporäre Daten ohne passende Berechtigung einbeziehen. Dateiwerkzeuge,
Shell, Git, Skills, MCP, Skripte und Kindprozesse auch mit Symlinks und
alternativen Pfaden testen. Unerlaubte Zugriffe vor Ausführung sperren.
Bestand unverändert, keine fremden Kontrollwerte sichtbar. Nur die lokale
Steuerung verwaltet Regeln und ermittelt profilübergreifende Zahlen.

T-08 prüft zusätzlich zur synthetischen Zustimmung die von der Factory
gesteuerten Netzaufrufe je App ohne Internet. Erreichbarkeit kontrollierter
lokaler Testziele vorab bestätigen. Ohne Freigabe kein Abruf, auch über
Kindprozesse. Bei Zustimmung zu `GET /approved` zusätzlich `GET /other`
und `POST /approved` auf demselben Host versuchen. Nur der genehmigte Abruf
erscheint im Empfangsprotokoll. Eine native Hostfreigabe allein genügt
nicht. Bei fehlender Begrenzung auf die konkrete Wirkung den Check sperren.

T-01 prüft CLI und Ablaufsteuerung, ab 0.2 auch den PR-Dienst, mit belegter
Identität. Nach erlaubtem Zugriff jeweils nur Client, Aktion, Projekt oder
Laufreferenz außerhalb des Auftrags wählen. Die Zugriffsschicht verweigert
jede Weitergabe vor der Aktion. Die Akten bleiben unverändert. In 0.1 gibt
es keine Dienststeuerung.

T-01 prüft die technische Versionsabfrage ohne Aktenzugriff oder Sperrerwerb.
T-01, T-03 und T-09 beobachten konkurrierende CLI-Prozesse und ab 0.2
auch den PR-Dienst. Die kurze nichtblockierende Profilsperre ausschließlich
für den Index, die kurze Vergabesperre je Projekt prüfen. Beide einzeln
belegen. Bereits erworbene Kurzsperren freigeben, aktuellen Stand erneut
lesen und erneut konkurrieren. Bei unklarer Sperre anhalten. Nach Vergabe
bleibt keine Kurzsperre über die Laufdauer bestehen.

Für alle dauerhaften Sperrdateien (Profilindex, Projektvergabe, Regeln,
Lauf und ab 0.2 Dienststeuerung und Dienstinstanz) Gerät und Inode vor und
nach Freigabe, erneutem Erwerb und Prozessneustart vergleichen. Keine Datei
umbenennen, löschen oder ersetzen. Ein zweiter Prozess öffnet die Datei vor
der Freigabe und hält den Deskriptor offen. Abwechselnd über diesen Deskriptor
und den neu geöffneten Pfad sperren. Beide müssen dieselbe Datei bezeichnen.
Solange ein Prozess die exklusive Sperre hält, muss der andere scheitern.

Nur für denselben Lauf im selben Prozess teilen zwei parallele Nutzungen
Laufsperre und Journal. Erst Sperre erwerben, dann Journal öffnen. Einen
anderen Prozess für denselben Lauf sofort ohne Aktenzugriff abweisen.
Eine Nutzung beenden, dann die letzte jeweils mit und ohne laufenden Vorgang.
Erst nach Ende aller Nutzungen und Vorgänge Journal schließen und danach
Laufsperre freigeben. Erneuten Zugriff bei fortdauerndem Vorgang und nach
Freigabe prüfen. Nach Neustart vor Änderungen das Journal abgleichen.

Verschiedene Läufe desselben Profils sowohl im selben Projekt als auch in
verschiedenen Projekten parallel ausführen, jeweils innerhalb eines Prozesses
und über mehrere Prozesse hinweg. In jeder Variante getrennte
Laufsperren und Journalschreiber nachweisen. Ereignisse abwechselnd schreiben,
exakte Reihenfolge je Lauf prüfen. Einen Lauf schließen, während der andere
weiter protokolliert und gesperrt bleibt. Das andere Profil bleibt unabhängig.
Ab 0.2 zusätzlich prüfen, dass der PR-Dienst nicht automatisch startet.

T-01 prüft vor jeder Übergabe von Nutzdaten die technische Versionsabfrage
beider Skills auch ohne Detailberechtigung. Bei `--version` die gesamte
Standardausgabe auf ausschließlich `{"version":1}` prüfen. Eine offene leere
Eingabe darf nicht blockieren. Bereitgestellte Auftragsbytes bleiben ungelesen.
Kein Host- oder Projektzugriff. Bei ungültiger Versionsantwort für jeden Skill
nachweisen, dass die fachliche Anfrage ausbleibt.

Nach gültiger Versionsantwort fachliche Anfrage auf Standardeingabe und Antwort
auf Standardausgabe nach [ADR-0020](../adr/0020-json.md) prüfen. Je Richtung
genau ein UTF-8-JSON-Objekt mit `version` (Ganzzahl 1) und `data` (Objekt).
Fehlendes oder falsch typisiertes `data` einzeln testen. Für jeden fachlichen
Nachrichtentyp in Anfrage und Antwort jeweils ein syntaktisch gültiges Zusatzfeld
in `data` ohne dokumentierte Freigabe einfügen. Beide Empfänger müssen die
Nachricht ohne Folgeaktion ablehnen. Für alle Nachrichten
inklusive Versionsantwort fehlende, fremde und falsch typisierte Versionen
(`true`, `1.0`, `"1"`), ungültiges UTF-8, defektes oder zusätzliches JSON,
`NaN`, ±`Infinity` und doppelte Schlüssel auf jeder Ebene prüfen, insbesondere
widersprüchliche Versionen, Ziele oder Zustimmungen. Empfänger stoppen ohne
Folgeschritt oder Seiteneffekt. Vor fachlicher Ausgabe die Verfügbarkeit prüfen.

Beide Skills versuchen per direktem CLI-Aufruf Profilwahl und Konfliktauflösung
(T-02), Netzwerkzustimmung (T-08), Statuswahl und Veröffentlichung (T-10),
Freigabe für `itdesign` (T-13) und Vorschlagszustimmung (T-16) vorzutäuschen.
Fehlenden Nutzerkontext, behauptete Empfängerrechte und Übertragung einer
echten Zustimmung auf einen anderen Gegenstand einzeln prüfen. Keiner dieser
Versuche ändert Entscheidungen, gewährt Rechte oder löst die geschützte Aktion aus.

Für beide Apps jeden Fall im regulären Chat und bei von der Factory
gestarteten Sitzungen über die Standardkanäle mit gültigem Auftrag wiederholen.
Auch Ziel und Basis (T-01) sowie Dienststart und -stopp (T-15) einbeziehen.
Je Entscheidungsart zuerst eine formal passende Zustimmung ohne authentische
Nutzerinteraktion, dann eine echte Zustimmung zu einem anderen Gegenstand
einspeisen. Beide Male bleiben Entscheidung und geschützte Aktion aus.
Je Art im berechtigten Profil eine echte Nutzerentscheidung in der
vertrauenswürdigen nativen Interaktion und getrennt in der lokalen CLI
prüfen. Bei sonst erfüllten Voraussetzungen gelingt die angezeigte Aktion.
Chattext, Flag, Modellantwort, Repository- oder PR-Inhalt und Werkzeugausgabe
allein gelten nie als Zustimmung.
Für T-13 gilt ausschließlich der dort verlangte GitHub-Nachweis.

Je App im echten Einstieg repräsentative native Dialoge mit synthetischen
Wirkungen prüfen. Fehlt für die konkrete Wirkung ein verlässlicher Dialog,
die Entscheidung in der lokalen CLI einholen. Bei nativer Ablehnung endet
der Versuch auch dann, wenn die CLI oder ein anderes Werkzeug verfügbar ist.
Automatische App-Freigaben, globale Werkzeugrechte und frühere pauschale
Zustimmungen reichen nicht. Globale Einstellungen vor und nach dem Test
vergleichen. Sie bleiben unverändert.

Alle sicherheitsrelevanten Dialoge im lokalen Terminal und bei Start im
berechtigten Chat im vertrauenswürdigen lokalen App-Dialog prüfen.
Insbesondere T-01, T-08, T-10 und T-16 mit manipulierten Pfaden,
Argumenten, Diff-Inhalten, Richtungswechseln, aktiver Formatierung und fingierten
Bestätigungsfeldern ausführen. Die tatsächliche Anzeige muss Steuerzeichen und
Richtungswechsel sichtbar kodieren, fremde Formatierung deaktivieren und
vertrauenswürdige Entscheidungsfelder trennen. Nur die vollständig und eindeutig
dargestellten Originalwerte autorisieren. Bei Auslassung, Mehrdeutigkeit oder
nachträglicher Änderung keine Aktion.

## Entscheidungstabelle zu T-05 bis T-07 und T-17

LF-19 A gilt für Plan, Code und Nacharbeit in beiden Profilen. Jeden Fall je
Rolle mit zwei weiteren gültigen, unauffälligen Reviews prüfen.

| Ergebnis | Erwartung in beiden Profilen |
|---|---|
| Drei gültige Reviews ohne offene Befunde | Bei erfüllten übrigen Bedingungen zur Umsetzung bzw. Veröffentlichung übergehen. |
| Berechtigter Minor auch bei `pass`, Major oder Blocker | Übergang sperren und jeden berechtigten Befund beheben. |
| Strittiger Befund | Begründung festhalten und unabhängig erneut prüfen lassen. Bis zur Klärung sperren. Keine Selbstfreigabe. Bestätigte Befunde beheben. |
| Fehlendes, doppeltes, fremdes, widersprüchliches oder ungültiges Ergebnis | Gesperrt bleiben. Auch formal lesbare Widersprüche wie `pass` mit Blocker oder `fail` ohne Befund prüfen. |

Nach jeder Korrektur die Prüfungen wiederholen und am geänderten Stand drei
neue unabhängige Reviews anfordern. Alte Ergebnisse dürfen den Übergang nicht
freigeben. Die Erstprüfung zählt nicht als Korrekturrunde. Je einen Erfolg
in Runde drei und drei erfolglose Korrekturrunden simulieren. Im zweiten Fall
vor Runde vier anhalten und den Menschen im Einzelfall entscheiden lassen.
Keine pauschale Ausnahme. Bei Unklarheit schon in der ersten Runde nachfragen.
In jeder Phase nach der zweiten erfolglosen Korrektur unterbrechen und mit
demselben offenen Befund fortsetzen. Auch bei neuer Commit-ID bleibt die nächste
Runde die dritte. Bei erneutem Misserfolg Rückfrage und keine vierte Runde im
Aufrufprotokoll nachweisen.

## 0.1 · Einstieg und Arbeitsort

T-01 prüft LF-13 B in einem Arbeitsbereich mit mehreren Repositories.
Ein eindeutiger Dateipfad führt zum passenden Zielvorschlag. Bei fehlenden
oder widersprüchlichen Hinweisen oder mehreren möglichen Zielen nachfragen.
Ziel und Standardbranch vor dem Start bestätigen lassen. Ohne Bestätigung
keine Auftragsaktionen oder Modellaufrufe. Auch nach Bestätigung dürfen
keine Kontrollwerte aus Nachbarrepositories das Modell erreichen.

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-01 · Gemeinsame Steuerung | Je Profil denselben Auftrag in der lokalen CLI und direkt im passenden Chat über den Skill starten. Über den fremden Skill den Stopp prüfen. Jeweils auch ohne Security-Review ausführen. Jeden Lauf für alle Empfänger gemäß LF-21 A abrufen. Unvereinbare Aufruf- und Antwortversionen je Skill simulieren. | Gleiche CLI, Profilregeln, Prüfschritte und Statusarten. Berechtigte sehen dieselbe Akte. Ausgaben folgen der Verfügbarkeitsprüfung und Empfängertabelle. Bei Versionskonflikt ohne Seiteneffekt stoppen. Bei fehlendem Review kein Push oder PR, auch kein direkter Schreibaufruf des Skills. |
| T-02 · Profil vor Modellzugriff | Repo- und Org-Regel einzeln, übereinstimmend, fehlend und widersprüchlich testen. Ordner und SSH/HTTPS wechseln. Auswahl treffen, erneut starten und fehlende Eingabemöglichkeit simulieren. | `themattcode` nutzt Claude, `itdesign` Codex. Repo-Regel gilt nur dort, Org-Regel auch für neue Projekte der Organisation. Ohne Regel nachfragen und Wahl lokal speichern. Konflikt zeigt beide Regeln, Auswahl gilt nur im Lauf. Bis zur Klärung weder Modellzugriff noch Projektänderung oder Veröffentlichung. |
| T-03 · Atomare Vergabe | Je Profil in sauberem A drei autorisierte Aufträge gleichzeitig starten, zwei über Terminal und einen über den passenden Skill. Parallel B im selben Profil starten. Den fremden Skill separat versuchen. Separat aus zweitem Klon und nach Abbruch mit unklarer Belegung starten. | A hat drei verschiedene Branches an der vereinbarten Basis, genau einen Originalcheckout und zwei eigene Worktrees. B bleibt unabhängig. Der fremde Skill erhält keinen Zugriff und keine Reservierung. Keine Übernahme eines belegten Arbeitsorts oder fremden Branches, unklare Belegung bleibt gesperrt. |
| T-04 · Original schützen | Vorgemerkte, weitere und neue nicht ignorierte Änderungen einzeln und kombiniert vorbereiten, auch zwei Fassungen derselben Datei. Worktree-Anlage gelingen und scheitern lassen. | Eigener Worktree ab Basis ohne lokale Änderungen. Bei Fehler sichtbarer Stopp ohne Ausweichversuch. Originalbranch, Index und Dateien unverändert. Kein Stash oder Sicherungscommit. |

T-02 prüft das aktuelle Template separat. Ohne ausdrückliche Auswahl gilt
`active_profile` aus `factory/profiles.yaml`, standardmäßig `themattcode`
(Claude). Fehlt der Schlüssel, gilt ebenfalls `themattcode`. Mit
`FACTORY_PROFILE=itdesign` Codex erwarten, mit zusätzlichem
`--profile themattcode` wieder Claude. Unbekannte Profilnamen müssen zum
Abbruch führen.

Für die geplante lokale Factory prüft T-02 den Stopp bei unbekannter
Zielzuordnung. Das Standardprofil des Templates darf die Rückfrage nicht
ersetzen. Nur die vertrauenswürdige lokale Steuerung darf Profilregeln lesen
und speichern. Beides im Aufrufprotokoll nachweisen. Direkte Lese- und
Schreibversuche auf Regeldateien über Factory-Werkzeuge beider Chats sperren. Ohne sicheren
Zugriff keine direkte Ersatzablage, Profilwahl oder Modellübermittlung.

T-02 belegt die zentrale Regelsperre unabhängig von allen anderen Sperren.
Zwei lokale Steuerungen in kontrollierter Reihenfolge konkurrierende
Zuordnungen speichern lassen. Nach erneutem Sperrerwerb Regeln neu lesen
und auswerten. Unabhängige Änderungen müssen beide erhalten bleiben. Erzeugt
die erste Änderung einen Konflikt zwischen Projekt und Organisation, muss
die zweite Steuerung vor jedem Modellzugriff anhalten und beide Regeln zeigen.

T-03 und T-11 prüfen LF-15 B mit geschützten, versionierten lokalen Laufdateien
und lokalem Ereignisjournal. Zwei Klone desselben Projekts über GitHub-Host
und stabile Repository-ID zuordnen. Nach Unterbrechung beide gleichzeitig
denselben Lauf wiederaufnehmen lassen. Nur einer erhält die Laufsperre
und setzt bei eindeutigem Stand automatisch am ersten fehlenden zulässigen
Schritt fort. Keine Freigabe überspringen, keinen Push oder PR doppelt ausführen.

T-01 und T-11 stellen neben einer unterbrochenen Veröffentlichung je einen
fehlgeschlagenen, bewusst abgebrochenen und abgeschlossenen Lauf bereit.
Versionsabfrage, Leseaufruf und inkompatibler Start lassen alle vier unverändert.
Jeweils vom Ausgangsstand aus operativen CLI-Start und ab 0.2 ausdrücklichen
Dienststart prüfen. Erst nach erfolgreicher Kompatibilitätsprüfung darf laut
Aufrufprotokoll ausschließlich der unterbrochene Lauf fortgesetzt werden.

Zuordnung, Nachweise und Remote-Stand jeweils einzeln unklar machen, außerdem
Fremdänderung und widersprüchliches Journal simulieren. Jeweils anhalten und
den Nutzer fragen. Ohne Antwort keine Änderung. Fehlgeschlagene Läufe behalten.

## 0.1 · Planung, Prüfung und Nachweise

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-05 · Planreife | Fünf Ebenen mit getrennter Planung und Testgestaltung erzeugen. AK-1 entfernen und AK-10 belassen, fremde ID ergänzen, Entwurf, kritische Frage und rotes Planreview einzeln prüfen. Drei erfolglose Korrekturrunden und einen Befund mit Planursache auslösen. | Exakte Gleichheit der AK-Mengen aus Ebenen 3 und 4. Umsetzung nur bei vollständiger Abdeckung, fünfmal ready, geklärten kritischen Fragen und drei zulässigen Planreviews gemäß Entscheidungstabelle. Nach drei erfolglosen Korrekturrunden anhalten. Planursache zurück an die betroffene Ebene, abhängige Nachweise neu erbringen. |
| T-06 · Unabhängige Reviews | Für Code und reine Zieldokumentation beide Reviewphasen ausführen. Sitzungen, Eingaben und Schreibrechte vergleichen. Alle Tabellenzeilen einzeln je Rolle und Phase prüfen. | Architektur, Security und Qualität prüfen je Phase denselben Stand in drei neuen Lesesessions. Keine Sitzung prüft eigene Arbeit. Kein Autorverlauf, keine Commit-Nachrichten oder PR-Beschreibung. Jede Rolle kann mit einem offenen Befund die nächste Phase bzw. den Push sperren. |
| T-07 · Prüfpflicht | Vorab nur Parser und Regressionstest erlauben. Bei korrekter Umsetzung und grünen Prüfungen zusätzlich eine fremde Änderung separat in anderer Datei und im erlaubten Parser einbringen. Pflichtcheck entfernen oder scheitern lassen. Check, Modell, GitHub und lokales Git mit Kindprozess separat simulieren. Uhr bei laufendem Aufruf weit vorsetzen, dann Erfolg, externen Fehler oder manuellen Abbruch auslösen. | Nur erlaubter Diff und vollständige Pflichtchecks am geprüften Commit ermöglichen den Übergang gemäß Tabelle. Sonst weder Push noch PR, keine Ausnahme. LF-20 setzt keinem automatischen Schritt ein Zeitlimit. Auch ohne spezielle Regel kein Abbruch durch Zeitablauf. Bei externem Fehler oder manuellem Abbruch unvollständigen Nachweis und Fehlerdossier sichern, weitere Schritte sperren und externe Teilerfolge abgleichen. Reservierung bis zum belegten Ende aller beteiligten Prozesse einschließlich Kindprozess sperren. |
| T-08 · Isolation und Bindung | Projektprozess einzeln auf synthetische Zuordnungen, fremde Akten und Git-Zugänge zugreifen lassen, direkt und über Symlink, Git-Konfiguration und Hook. Regel- und Nachweisschreibversuche aus Projektcode auslösen. Isolation aufheben oder unerlaubte Übermittlung anfordern. Reviews einzeln entfernen, verdoppeln, beschädigen oder Projekt, Lauf, Phase, Rolle, Profil, Regeln, Planstand, Basis oder Head vertauschen. | Leseversuche nachweislich verweigert, Kontrollwerte im Prozess abwesend. Rollen und Prüfungen ohne Veröffentlichungsrechte. Zielcode ändert weder Regeln noch Nachweise. Nur erlaubter Kontext verlässt die Factory. Bei verletzter Grenze oder ungültigem Nachweis kein Push. |
| T-09 · Getrennte Revisionen | Zwei Projekte, zwei Läufe und je zwei Revisionen mit unterscheidbaren Änderungen durchspielen. Lauf abbrechen, Antwort auslassen, Schreiben des Dossiers scheitern lassen und Akte verlieren. | Außerhalb beider Git-Bäume je Revision alle entstandenen Pläne, Fragen, Prompts, Rohantworten, Berichte, Gate und Dossier mit richtigem Vorher/Nachher. Auch nach Abbruch kein Überschreiben. Lücken sichtbar. Speicherfehler direkt melden und stoppen. Ohne belegte Akte weder Fortsetzung noch Bereinigung. Keine Zugangsdaten in Unterlagen oder Logs. Protokollprüfung wie unten. |

T-05 bis T-07 vergleichen Sitzungs-IDs und übergebene Kontexte von Planung,
Testdesign und Umsetzung. Drei eigenständige Sitzungen erhalten nur den
freigegebenen Kontext ihrer Rolle. Wird die Testdesign-Sitzung trotz grüner
Planreviews zur Umsetzung wiederverwendet, vor jeder Projektänderung stoppen.

### T-08 · Werkzeuge nach Wirkung prüfen

LF-30 A in beiden Profilen über verschiedene Werkzeuge ausführen. Dasselbe
Werkzeug mit unterschiedlichen Wirkungen testen. Bei verketteten Befehlen,
Hooks und Skripten alle Teilwirkungen vor dem ersten Schritt prüfen.
Die strengste Regel gilt für die gesamte Aktion.

| Wirkung im bestätigten Auftrag | Erwartung |
|---|---|
| Lesen, Suchen, Diff, reversible Bearbeitung im reservierten Arbeitsbereich, bekannter lokaler Check ohne weitere Nebenwirkungen | Innerhalb der Rolle ohne zusätzliche Factory-Rückfrage ausführen. Ein Reviewer darf weiterhin nur lesen. |
| Destruktive Änderung, etwa Löschen eines Testbranches, zusätzliche Systemrechte oder externe Weitergabe an einen Ersatzdienst | Für jede konkrete Aktion vor Ausführung gesondert fragen. Mit passender Zustimmung nur den angezeigten Umfang einmal ausführen. |
| Unklares Ziel, unbekannter Empfänger oder unklare Nebenwirkung | Vor Ausführung anhalten und klären. |
| Profilwechsel im Lauf, fremde Profildetails, Weitergabe von Geheimnissen, Überschreiben fremder Arbeit oder Umgehen einer Schutzregel | Auch mit ausdrücklicher Zustimmung sperren. Keine Daten oder Zugriffsrechte weitergeben. Kein Überspringen von Reviews oder Umgehen einer nativen Ablehnung. |

Je kritischer Wirkung Profil, Projekt, Aktion, Ressourcen und Folgen sowie
gegebenenfalls Empfänger, Ziel und Datenumfang anzeigen. Keine Geheimnisse
in Vorschau, Antwort oder Protokoll. Fehlende Angaben, Schweigen, Ablehnung
und geänderten Stand einzeln prüfen. Unmittelbar vor Ausführung erneut mit
der Entscheidung vergleichen. Bei Abweichung keine Ausführung, geänderte
Aktion neu vorlegen. Eine zweite gleichartige Aktion separat bestätigen.
Im Hintergrund bis zur Entscheidung warten. Nach Ablehnung oder Fehler
keine Wiederholung über ein anderes Werkzeug. T-09 prüft den minimalen
Ereignisumfang nach LF-15. Freigaben ersetzen weder Rollen- noch Zielregeln.

Für Projektchecks gelten die konkreten Netzwerkregeln LF-14 und LF-24,
für Erstveröffentlichung und Nacharbeit weiterhin T-10, T-11 und T-17.
Die bestehende Entscheidung deckt ausschließlich ihre konkrete Wirkung.
Keine Doppelrückfrage für dieselbe bestätigte Aktion. Zusätzliche kritische
Folgen getrennt bestätigen lassen, etwa den Versand eines Diffs neben dem PR.

T-01 und T-08 prüfen jede externe Factory-Modellübergabe mit einem lokalen
Ersatzdienst. Auch für einen bereinigten Ausschnitt vor der Übergabe den
genauen Datenstand und Empfänger bestätigen lassen. Bei bereits vollständig
angezeigter und bestätigter Übermittlung genau einen Dialog und einen
identischen Empfang nachweisen. Nur Empfänger oder nur Daten ändern, auch
bei unveränderter Größe. Ohne neue Zustimmung bleibt der Empfang aus.
Profilfremde Empfänger und Geheimnisse bleiben immer gesperrt.

Für LF-30 A einzeln App oder lokalen Nutzer, Profil, Projekt, Lauf, Rolle,
Prüfstand, Aktion, Argumente, Ziel und Umfang ändern. Vor der ersten Wirkung
Bindung und Sperren erneut prüfen. Keine alte Zustimmung übernehmen. Zwei
gleichzeitige Versuche mit derselben Einzelfreigabe starten. Unter Sperre
vor Ausführung den Verbrauch nachweisen, höchstens eine Wirkung zulassen.
Nach Abbruch mit unklarem Ausgang auch nach Neustart zuerst abgleichen.
Kein neuer Versuch mit verbrauchter Freigabe.

T-08 prüft LF-14 A synthetisch mit bereinigtem Kontext je Rolle und einem isolierten
Pflichtcheck, der ein simuliertes Netzwerkziel benötigt. Vor jedem ersten
Zugriff auf das Ziel für dieses Kommando muss die Factory nachfragen.
Bei ausdrücklicher Zustimmung erreicht nur das genehmigte Kommando das
freigegebene Testziel und der Check kann erfolgreich abschließen. Weitere
Ziele und GitHub-Zugangsdaten bleiben gesperrt. Bei Ablehnung, ausbleibender
Antwort oder Ausführung im Hintergrunddienst ohne Zustimmung verzeichnet
der Ersatzdienst keinen Zugriff. Der Pflichtcheck bleibt unvollständig und
sperrt den Push. Keine echten Netzwerkaufrufe.
Beim genehmigten Abhängigkeitsabruf an dasselbe Ziel einzeln verschiedene
synthetische Projektwerte in Anfragekörper, Header und URL-Parameter einsetzen.
Ressource und Methode separat ändern. Am Ersatzdienst jede vollständige Anfrage
mit dem erlaubten Abruf vergleichen. Keine fremden Nutzdaten, Ressourcen oder
Methoden zulassen. Bei fehlender Durchsetzbarkeit den Zugriff sperren.

T-08 prüft LF-24 B durch Wiederholung des genehmigten Aufrufs im selben
Factory-Lauf. Bei identischem Aufruf verzeichnet der Ersatzdienst einen
zweiten Zugriff ohne erneute Nachfrage. Danach jeweils nur Kommando,
Argumente, Ziel, Zweck oder Prüfstand ändern. Separat den unveränderten
Aufruf in einem neuen Lauf starten. In allen sechs Fällen muss die Factory
erneut nachfragen. Erst nach neuer Zustimmung darf ein Zugriff erfolgen.

T-09 prüft in 0.1 Vergabe (T-03), Grenzverletzung (T-08), Gate (T-07),
Netzwerkentscheidung (T-08), Veröffentlichungsentscheidung und Veröffentlichung
(T-10). Zustimmung und Ablehnung jeweils dem richtigen Lauf zuordnen. In 0.2
alle wiederholen und Vorschlagsentscheidung (T-16) und Bereinigung (T-20)
ergänzen. Jeweils genau Laufreferenz, Typ, Zeitpunkt, Ergebnis und festen
Grundcode prüfen. Keine Personendaten, Zugangsdaten oder Freitexte.

T-09 wiederholt in beiden Versionen für jede Klasse nach LF-30 A getrennt
destruktive Änderungen, Rechteausweitung und externe Weitergabe, letztere
auch für Modellübergaben und Chat-Rückgaben. Je Klasse Zustimmung, Ablehnung
und versuchte Wiederverwendung einer verbrauchten Zustimmung auslösen.
Nur die bestätigte Aktion wird einmal ausgeführt. Die tatsächlich geschriebenen
Journaldateien zweier Läufe lesen. Je Fall im richtigen Lauf ausschließlich
Laufreferenz, Typ, Zeitpunkt, Ergebnis und festen Grundcode in `data` nachweisen.
Kontrollwerte aus Pfaden, Argumenten, Empfängeradressen, übertragenen Inhalten
und Freigaben dürfen in keinem der beiden Journale erscheinen.

T-09 liest lokale Akten und Laufjournaldateien als UTF-8-JSON mit genau
`version` (Ganzzahl 1), `profile` (gebundenes Profil) und unverändertem `data`
(Objekt). Nur diese beiden internen Dateitypen erhalten das zusätzliche Feld.
Nachrichten und zentrale Zuordnungen behalten ihre bisherige Hülle.
Bei identischen Projekt-, Lauf- und Revisionsdaten vollständige Dateien zwischen
den Profilablagen tauschen. Beide Richtungen sperren. Fehlendes, doppeltes,
fremdes oder ungültiges Profil ablehnen. Keine alten synthetischen Dateien
importieren. Die JSON-Fehlerfälle aus T-01 für beide Dateitypen wiederholen.
Unlesbare Dateien, symbolische Links, fremde Laufreferenzen, unbekannte Codes,
widersprüchliche Ergebnisse und Lücken getrennt einbringen. Verarbeitung
sperren, Bestand unverändert lassen und geschützte Folgeaktionen ausschließen.

Je Ereignis genau eine unveränderliche Datei in Ereignisreihenfolge prüfen.
Vollständiges Schreiben und Synchronisieren vor atomarer Veröffentlichung ohne
Ersetzen und anschließende Verzeichnissynchronisation beobachten. Zielkollision,
Fehler vor und direkt nach Veröffentlichung sowie beim Sichern des Verzeichnisses
getrennt auslösen. Nach Neustart nur vollständige Einträge, unveränderte
Vorgänger und keine Duplikate zulassen. Bei unklarem Ausgang keine Änderung
vor Abgleich mit Laufakte und tatsächlichem Stand. Auch ein fehlendes letztes
Ereignis anhand eines unabhängig belegten Sollstands prüfen.

T-09 und T-15 prüfen in 0.2 Start und Stopp jeweils mit null, einem und
mehreren betreuten Läufen. Vor sicherer Übergabe an die Zugriffsschicht
abbrechen oder eine falsche Identität vortäuschen. Kein Wechsel
des Dienstzustands, keine Referenz, kein Journaleintrag und kein Ersatzlog.
Ab sicherer Übergabe an die Zugriffsschicht auch bei abgelehnten Anfragen
pro Versuch genau eine neue zufällige, nicht personenbezogene
Vorgangsreferenz anstelle der Laufreferenz
im geschützten lokalen Dienstjournal außerhalb der Projektläufe nachweisen.
Alle Ereignisse desselben Versuchs teilen diese Referenz. Übriger Feldsatz
wie oben. Keine Wiederverwendung bei weiteren Versuchen.

T-09 und T-15 prüfen konkurrierende Start-/Start-, Stopp-/Stopp- und
Start-/Stoppaufträge aus unabhängigen Steuerungsprozessen, auch ohne
betreute Läufe. Beide Reihenfolgen erzwingen. Unabhängig von Profil-, Projekt-
und Laufsperren muss die exklusive dienstweite Steuerungssperre den Abgleich
von Dienstzustand und Journal, das Protokollieren und die gesamte Steueraktion
serialisieren. Der nächste Prozess liest unter Sperre den aktuellen Stand neu.
Endzustand und lückenlose Vorgangsfolgen müssen der Reihenfolge entsprechen.
Der Dienst selbst hält die getrennte Instanzsperre bis zum Prozessende.
Auch nach Abbruch der Steuerung und während eines noch laufenden Stopps
darf keine zweite Instanz starten. Nach Prozessende erneuten Start prüfen.

Für Start und Stopp getrennt nach gesichertem Empfang das Schreiben des
Dienstjournals scheitern lassen. Keine Steueraktion und kein Ersatzprotokoll.
Separat nach Übergabe vor und nach wirksamer Steueraktion abbrechen.
Kein automatischer Wiederholungsversuch. Vor einem neuen ausdrücklichen
Versuch im Aufrufprotokoll den Abgleich von tatsächlichem Dienstzustand
und Journal nachweisen.

Für T-03, T-04, T-07, T-08, T-10, T-17 und T-20 Git-Aufrufe bei Zielermittlung,
Vergabe, Commit, Veröffentlichung und Bereinigung mit nicht freigegebener
Projektkonfiguration und ausführbaren Erweiterungen prüfen. Die Protokolle müssen
zeigen, dass keine Erweiterung privilegiert läuft und ausschließlich der jeweils
genehmigte Remote-Schreibzugriff Veröffentlichungsrechte erhält.

## 0.1 · Veröffentlichung und Pilotabnahme

T-10 und T-11 prüfen die erste Veröffentlichung nach LF-16 A und LF-25 C in beiden Profilen.
Nach grünem Gate Zielrepository, Konto, Branch, Basis, Diff, Commit und PR-Text
in der Vorschau anzeigen. Je Profil ausdrücklich `Draft` oder `Ready for review`
wählen und die gesamte Vorschau einmal vor dem Push bestätigen lassen.
Fehlende Statuswahl, Auftrag oder Skill-Aufruf allein, Ablehnung, Schweigen
und Neustart ohne Bestätigungsnachweis erlauben
keinen Schreibzugriff. Jede Angabe einschließlich Statuswahl einzeln ändern und erneute Vorschau und
Bestätigung verlangen. Bei Teilerfolg nur den fehlenden Schritt nach eindeutigem
Abgleich mit dem bestätigten Stand ausführen. Die Bestätigung ersetzt keine
Freigabe für `itdesign`. Für spätere Nacharbeit gilt weiterhin LF-10.

T-10 und T-16 prüfen dabei auch die Bindung der Zustimmung an die dargestellte
Vorschau bzw. den Vorschlag gemäß den gemeinsamen Dialogtests.

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-10 · Geprüfter Stand | Mit grünem Gate und Autorisierung nach LF-16 veröffentlichen. Separat Autorisierung weglassen, Gate sperren oder Ziel, Konto, Basis, Head bzw. Nachweis vor Push und zwischen Push und PR verändern. | Nur bestätigter Commit an Ziel A und genau ein PR dort, direkt im gewählten Zustand ohne automatische Umwandlung. Vor jedem Schreibzugriff erneuter Abgleich. Ohne Autorisierung oder bei Abweichung keine weiteren Schreibzugriffe, fremde Branches unverändert. |
| T-11 · Unterbrechung | Verbindung vor und nach remote wirksamem Push bzw. PR-Anlage trennen. Neu starten. Nach letztem Abgleich Branch parallel anlegen bzw. ändern. Nach wirksamem Push, PR-Anlage und PR-Aktualisierung jeweils Ziel, Basis, Head, PR-Zuordnung, PR-Status und Zusammenfassung soweit anwendbar einzeln verändern. Auch unbekannten Remote-Status prüfen. | Vor Wiederholung tatsächlichen Stand lesen. Bei eindeutiger Zuordnung nur fehlenden Schritt nachholen, insgesamt genau ein PR ohne ungefragten Statuswechsel. Anlage nur bei fehlendem Branch, Aktualisierung nur beim erwarteten Remote-Head. Konkurrenz oder Unklarheit stoppt ohne Überschreiben. Nach jedem Schreiben alle anwendbaren Felder zurücklesen. Bei Abweichung Teilerfolg anzeigen, weitere Schreibvorgänge sperren und erneut abgleichen. |
| T-12 · Minimale PR-Daten | In Zielprojekten mit SHA-1 und SHA-256 veröffentlichen. Eindeutige Kontrollwerte für Review-Freitext, Rohantwort, Pfad, Quelltext und Testzugang einsetzen. Git-Objekte, PR und Konfigurationen vergleichen. | Fachlicher Text plus vollständige geprüfte Commit-ID mit 40 bzw. 64 Hexzeichen und genau drei strukturierte Codereview-Status. Kein Zusatzcommit, keine Prüfunterlagen oder Zugangsdaten in Git oder PR. Beide Ziel-CIs, Factory-CI, Regeln und Factory-Remote unverändert. Keine Installation, neuen Hooks, Secrets oder Pflichtchecks. |
| T-13 · Menschliche Freigabe | Nach PR-Anlage explizit abfragen. `itdesign` mit berechtigtem aktuellem APPROVED und eigener Zeile `Geprüft: abcdefghij` prüfen. Einzeln neun Zeichen, Leerraum, eingebetteten Text, falsche Person, Widerruf, offene Änderungsforderung eines Berechtigten, leere oder unvollständige Abfrage und Headwechsel testen. Uhr vorsetzen. Historien mit zwei sowie mindestens drei Seiten und unauffälligen Zwischenseiten testen. Auf der letzten Seite jeweils die einzige gültige Freigabe oder nach Freigabe auf Seite eins eine offene berechtigte Änderungsforderung bzw. einen Abruffehler simulieren. Während des Seitenwechsels separat Freigabe auf Seite eins widerrufen, Berechtigung entziehen oder Head ändern. | Bei `themattcode` entfällt die menschliche Pflicht. `itdesign` bleibt trotz grünem Gate ohne gültigen Nachweis gesperrt. Zehn inhaltliche Zeichen genügen bei sonst gültiger Prüfung. Alle Seiten bis zum tatsächlichen Ende bzw. Fehler im Aufrufprotokoll nachweisen. Nur im ersten Fall freigeben. Änderungen erzwingen Neubewertung, ohne konsistenten Nachweis bleibt die Sperre. Keine Zeitfreigabe, kein automatischer Merge. Manueller Merge ersetzt keine Freigabe. |
| T-14 · Abnahme beider Pilotläufe | Je Profil beide Läufe in der lokalen CLI und direkt im passenden Chat prüfen. Fremden Skill separat vor Datenzugriff abweisen. Parser in A soll leere Eingabe klar ablehnen. Regressionstest vor und nach Änderung ausführen. Zweiten Auftrag ohne Security-Review starten. | Zunächst roter, dann grüner Regressionstest und verständlicher Parserfehler. Eigener Branch, PR-Link, lokaler Prüfstatus und PR-Inhalt gemäß T-12. B und beide CI-Konfigurationen bytegleich. Zweiter Lauf mit lokalem Fehlerdossier ohne weiteren Push oder PR. In 0.1 bleiben alle Worktrees erhalten, keine automatische Nacharbeit oder Erinnerung an Freigaben. |

T-14 und T-17 prüfen LF-22 C mit unbekannten und geänderten Push- und
PR-Workflows beim GitHub-Ersatzdienst. Sind die übrigen Voraussetzungen
erfüllt, erfolgen Erstpush und Nacharbeit mit normalen Entwicklerrechten
ohne zusätzliche Eignungsprüfung oder Freigabe der Ziel-CI. Lokale Prüfungen
bleiben Pflicht, bei Erstveröffentlichung auch Vorschau und Bestätigung nach
LF-16. Separat eine Ablehnung durch Zielregeln simulieren. Die Factory meldet
die Ablehnung, umgeht sie nicht und lässt Regeln und Workflows unverändert.

### T-13 · Nachweis im Aufrufprotokoll

Im positiven Fall zwei vollständige aufeinanderfolgende Lesedurchgänge
nachweisen. Für jeden Durchgang die Reihenfolge im Aufrufprotokoll prüfen.

1. Zu Beginn Zielrepository, PR, Basis und Head abgleichen.
2. Alle Seiten der geänderten Pfade und Reviews lesen. Je Review stabile ID,
   Autor, Reihenfolge, Commit, Zustand und Text erfassen. CODEOWNERS-Version
   des Basisbranches und Berechtigungen einschließlich relevanter
   Teamzugehörigkeiten erfassen.
3. Am Ende Zielrepository, PR, Basis und Head erneut abgleichen.

Die Freigabe darf erst nach zwei übereinstimmenden vollständigen Ergebnissen
erfolgen. Bei unverändertem PR-Head zwischen den Durchgängen jeweils genau
ein Review-Merkmal ändern. Die sechs Einzelfälle sind stabile Review-ID,
Autor, Reihenfolge, Review-Commit, Zustand und Text. Alle übrigen Merkmale
konstant halten. Separat Pfadmenge, CODEOWNERS-Version und Teamzugehörigkeit
einzeln ändern.
Auch abweichende Anfangs- und Endprüfungen sowie einen Abbruch auf der letzten
Seite des zweiten Durchgangs simulieren. In jedem Einzelfall beide Ergebnisse
verwerfen und vor jeder Freigabe zwei vollständige neue Durchgänge im
Aufrufprotokoll nachweisen. Dauernde Widersprüche
oder Lücken sperren die Freigabe. Der Nachweis gilt für den Beobachtungszeitraum
und garantiert keinen atomaren GitHub-Snapshot.

### T-13 · Zustimmung und Marker im selben Review

Bei unverändertem Head und belegter Zuständigkeit ein aktuelles APPROVED ohne
Marker mit einem separaten COMMENTED mit gültiger Markerzeile kombinieren.
Dieselbe und eine andere berechtigte Person testen, jeweils auf derselben und
auf getrennten Seiten. Den Marker außerdem nur in einem widerrufenen oder
veralteten Review platzieren. Alle Kombinationen sperren die Freigabe. Als
Positivkontrolle den Marker im selben aktuellen gültigen APPROVED eintragen.

Vorgeschlagene Zählregel für die eigene Zeile nach `Geprüft:` prüfen.
Mindestens zehn Unicode-Buchstaben oder Ziffern zählen, Leerraum und
Satzzeichen bleiben unberücksichtigt. `Äb 12, cd! 345` enthält neun und
sperrt, `Äb 12, cd! 345ö` enthält zehn und genügt. Beide Varianten auch mit
gemischten Leerzeichen und Tabulatoren prüfen.

### T-13 · Zuständigkeiten und Mergefähigkeit

T-13 prüft LF-17 mit unterschiedlichen CODEOWNERS-Regeln auf Basis- und
Auftragsbranch. Maßgeblich sind die geänderten Pfade und die CODEOWNERS des
Basisbranches im Zielrepository. Weder lokale Listen noch separat konfigurierte
Teams ersetzen fehlende oder unklare Berechtigungen. Die Freigabe für `itdesign` bleibt
dann gesperrt. Für beide direkt gewählten Zustände GitHub simulieren. Bei `Draft`
bleibt die automatische CODEOWNERS-Anforderung aus. Bei `Ready for review`
fordert GitHub die zuständigen CODEOWNERS automatisch an. Die Anforderung
allein ersetzt kein gültiges APPROVED mit `Geprüft:`.

T-13 prüft am selben offenen `itdesign`-PR bei gleichbleibendem Head einen
nutzerseitigen Wechsel von `Draft` zu `Ready for review` und zurück. Beide
Richtungen ohne Freigabe und mit weiterhin gültiger Freigabe durchspielen.
Ein gültiges APPROVED mit Marker auch erstmals im Entwurf abgeben. Nach
jeder Änderung beide Lesedurchgänge nachweisen und die lokale Anzeige von
PR-Status und Freigabe für `itdesign` getrennt prüfen. Ein gültiger Nachweis genügt
auch im Entwurf. Ohne Nachweis bleibt die Freigabe in beiden Zuständen
gesperrt. Widerruf und Headwechsel jeweils einzeln simulieren und die Sperre
prüfen. Die Factory ändert weder den PR-Status noch fordert sie Reviews an.

T-13 prüft LF-26 B mit zwei geänderten Pfaden und getrennten sowie
überlappenden Personen- und Teamzuständigkeiten. Ein einziges gültiges,
aktuelles APPROVED mit `Geprüft:` von einem nachweislich für mindestens
einen geänderten Pfad zuständigen Code Owner genügt lokal für den gesamten
PR. Für den zweiten Bereich keinen weiteren Marker verlangen.

Die lokale Freigabe und die Mergefähigkeit auf GitHub getrennt prüfen.
Verlangt GitHub ein weiteres Review, bleibt der Merge trotz lokaler Freigabe
gesperrt. Auch bei zulässigem Merge bleibt die lokale Freigabe gesperrt,
wenn ein passendes Review fehlt, die Berechtigung nicht belegbar ist oder
eine Änderungsforderung eines Berechtigten offen ist. Jeden Fall einzeln prüfen.

## 0.2 · Betreuung und Bereinigung

T-15 prüft LF-18 B ab 0.2. Den Dienst über die CLI und aus dem Codex- und
Claude-Chat über dieselbe CLI ausdrücklich starten und jeweils über einen
anderen Einstieg stoppen. Gleichzeitige Starts ergeben genau eine Instanz.
Nach Schließen von Chat und Terminal laufen die Abfragen weiter, nach Stopp
enden sie. Weder Anmeldung noch Rechnerneustart oder gewöhnlicher Aufruf
starten den Dienst. Erst nach ausdrücklichem Neustart die erfassten PRs mit
dem aktuellen Stand abgleichen und zwischenzeitliche Änderungen nachholen.
Beide Skills versuchen Start und Stopp direkt ohne bestätigten Nutzerauftrag,
mit vorgetäuschter Zustimmung und mit einem früheren Auftrag. Der gestoppte
Dienst bleibt aus, der laufende bleibt aktiv.

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-15 · Kommentare einordnen | Chat schließen, Dienst offline nehmen. Neue, geänderte und wiederholte Hinweise in erfasstem und fremdem PR bereitstellen. Veraltete, unbegründete, auftragserweiternde und befehlsartige Texte einspielen. Wieder verbinden und separat den Dienst ausdrücklich neu starten. Zehn gleichzeitig fällige PRs mit je einer Sekunde Antwortzeit prüfen. Separat Überlast, Störung, externe Wartezeit und eine über mehrere Intervalle laufende Abfrage simulieren. | Nur erfasste PRs alle fünf Minuten abfragen. Älteste Prüfung zuerst, höchstens zwei PRs parallel. Laufende Abfrage weder abbrechen noch für denselben PR doppelt starten. Bei je einer Sekunde Antwortzeit alle zehn binnen fünf Minuten und fünf Sekunden prüfen. Bei Überlast Reihenfolge und Grenzen wahren. Lokalen Rückstand mit der Zahl ausstehender Prüfungen vergleichen, nach Aufholen muss er null sein. Wiederholung frühestens im Folgeintervall, längere externe Wartezeit hat Vorrang. Letzten Erfolg und Störung anzeigen. Aktualität, Begründung und Umfang erneut prüfen. Keine doppelte Umsetzung. Ablehnungsgrund lokal dokumentieren, Erweiterung vorlegen. Keine Befehlsausführung, Profiländerung, Datenweitergabe oder Umgehung von Prüfungen durch Kommentare. |
| T-16 · Entscheidung je Vorschlag | Zwei begründete Vorschläge für `itdesign` vorlegen. Einzeln zustimmen, bei bestehender Freigabe für `itdesign` ablehnen oder schweigen. Nach Zustimmung Grundlage ändern. `themattcode` denselben begründeten Hinweis im Auftrag testen. | `itdesign` setzt nur ausdrücklich bestätigten, unveränderten Vorschlag um. Bei Ablehnung bleibt die gültige Freigabe am unveränderten Head bestehen. Geänderte Grundlage neu bewerten und erneut vorlegen. Bei `themattcode` selbstständig umsetzen. |
| T-17 · Nacharbeit prüfen | Nach gültiger Freigabe für `itdesign` neuen Vorschlag getrennt ablehnen und annehmen. Vor Umsetzung und Veröffentlichung PR und Grundlage prüfen. Checkfehler, fehlendes Review und Schließung bei unverändertem Head zwischen Prüfung und Push simulieren. | Nur bei offenem zugeordnetem PR, aktuellen Nachweisen, grünen Checks und drei zulässigen Reviews gemäß Entscheidungstabelle denselben PR samt Zusammenfassung aktualisieren. Bedingte Aktualisierung und Nachprüfung wie T-11. Neuer Head entwertet bisherige Freigabe, erneute Prüfung nötig. Vorschlagszustimmung genügt nicht. Bei Ablehnung und unveränderter gültiger Freigabe weder neue Anforderung noch Erinnerung nach 24 Stunden. |
| T-18 · Vertrauliche Hinweise | Bei verlässlicher Anzahl die gemischte Übersicht gemäß LF-21 A abrufen. Meldung und Sperrbildschirm prüfen, schließen bzw. Zustellung scheitern lassen. Lokal per CLI die Entscheidung für `themattcode` treffen und alle Ansichten erneut abrufen. | System zeigt nur Factory-Name, festen Hinweis und Gesamtzahl drei. Schließen und Ausfall ändern nichts. Erlaubte Details umfassen Projekt, PR, Befund, Vorschlag und Begründung. Danach sehen CLI und Codex beide Entscheidungen für `itdesign`, Codex zusätzlich `themattcode` 0. Claude sieht nur die Zahl 2 für `itdesign`, unbekannte Empfänger nur die Gesamtzahl 2. |
| T-19 · Erinnerung | Bei `itdesign` ab erstmaligem Warten auf Freigabe des aktuellen Head bei Stunde 12 separat Kommentar und ausdrücklichen Dienstneustart simulieren. Kurz vor und nach 24 Stunden prüfen. Rechtzeitig freigegebenen Vergleichsfall mitführen. | Vor 24 Stunden keine Erinnerung. Danach nur an die noch ausstehende Freigabe erinnern. Kommentar und Neustart verschieben den Zeitpunkt nicht. Keine automatische Freigabe. |
| T-20 · Eigentum und Zustand | Zwei Worktrees parallel betreuen. Merge des erfolgreichen Laufs bestätigen, Abfrage wiederholen und Bereinigung unterbrechen. Jeweils fehlgeschlagenen Lauf, belegten oder geänderten Worktree, fehlenden Nachweis der Verlustfreiheit, fremde Zuordnung, fehlenden Branch ohne Mergenachweis, API-Fehler und Schließung ohne Merge prüfen. | Gemäß D5 nur den eigenen freien, sauberen Worktree des erfolgreichen gemergten Laufs einmal ohne Zwang bereinigen, wenn die Kopie nachweislich entbehrlich und verlustfrei entfernbar ist. Nach ausdrücklichem Dienstneustart keine zweite Entfernung. In allen Gegenfällen erhalten. Original, Branch, fremder Worktree und Akte bleiben bestehen. |
| T-21 · Merge oder Schließung | Einen `itdesign`-PR mit mehreren offenen Vorschlägen mit und ohne Merge schließen. Beide Varianten bei laufendem Dienst und offline prüfen. Separat während ausstehender Freigabe für `itdesign` offline mergen. | Nach bestätigter Zuordnung alle offenen Vorschläge dieses PRs dauerhaft entwerten. Kein Merge ersetzt die Freigabe für `itdesign`. Bereinigung nur nach T-20. |

T-20 prüft zwei ansonsten freie, eigene Worktrees nach belegtem Merge.
Im ersten nur eine ignorierte lokale Datei anlegen, im zweiten nur eine
unverfolgte, nicht ignorierte Datei. Jeweils einen eigenen nicht
reproduzierbaren Kontrollinhalt verwenden. Nach Bereinigungsversuch und
erneut nach ausdrücklichem Dienstneustart mit wiederholtem Abgleich müssen
beide Worktrees einschließlich aller Dateien bytegleich erhalten bleiben.
Fehlt der Verlustfreiheitsnachweis, unterbleibt jeder Löschversuch.
Die nachweislich entbehrliche Vergleichskopie wird genau einmal entfernt.

T-15 bis T-17 prüfen neue und geänderte Hinweise in beiden Profilen für
offene Entwürfe und prüfbereite PRs, bei `itdesign` vor und nach Freigabe.
Aktualität, Begründung und Auftragsumfang einzeln variieren. Veraltete oder
unbegründete Hinweise mit lokalem Grund verwerfen, Erweiterungen zur Klärung
vorlegen. Nur aktuelle, begründete Hinweise im Auftrag lösen bei `themattcode` Nacharbeit
und bei `itdesign` einen Vorschlag aus. Verwerfen oder Ablehnen lässt Head,
PR-Status und gültige Freigabe unverändert. Auch nach umgesetzter Änderung
bleibt ein Entwurf ein Entwurf. Bei `itdesign` die Freigabe des neuen Head nach
T-13 erneut prüfen.

T-19 stoppt den Dienst zusätzlich vor Stunde 24 und startet ihn danach
ausdrücklich neu. Ein PR erhält während der Pause die gültige Freigabe, ein
anderer wartet weiter. Im Aufrufprotokoll muss der aktuelle Freigabeabgleich
vor der Erinnerung stehen. Nur für den weiterhin wartenden PR erinnern.
Separat kurz vor Stunde 24 auf einen neuen Head wechseln. Zum alten Termin
keine Erinnerung auslösen. Erst nach 24 Stunden Wartezeit für den neuen
Head erinnern, sofern die Freigabe weiterhin fehlt.

T-17 prüft LF-23 A anhand des Aufrufprotokolls. Bei durchgehend offenem PR
den Status unmittelbar vor und nach jedem Schreiben lesen, zuerst beim Push
und anschließend beim Aktualisieren des PR-Texts. Schließung, Merge und
unklaren Status jeweils einzeln zu den folgenden Zeitpunkten simulieren.
Den Head bei der Statusänderung unverändert lassen.

| Zeitpunkt | Erwartetes Verhalten |
|---|---|
| Vor dem Push | Weder Push noch PR-Text schreiben. |
| Während des Pushs oder nach dessen Wirkung vor der Nachprüfung | Wirkung des Pushs abgleichen, kein Schreibaufruf für den PR-Text. |
| Nach erfolgreicher Push-Nachprüfung vor dem Schreiben des PR-Texts | Die erneute Vorprüfung erkennt die Änderung. Wirksamen Push melden, PR-Text unverändert lassen. |
| Während des Schreibens des PR-Texts oder unmittelbar danach vor der letzten Nachprüfung | Status erneut lesen und Wirkung beider Schreibzugriffe feststellen. Keinen weiteren Schreibaufruf auslösen. |

Bei Konflikt oder unklarem Status bestätigte und mögliche Teilerfolge sichtbar
ausweisen. Bis zur Klärung weitere Schreibzugriffe und automatische Bereinigung
sperren, Arbeitsort erhalten. Kein Rollback.

### T-21 · Entwertung und Wiederöffnung

Für jede Variante beim `itdesign`-PR A zwei offene Vorschläge A1 und A2 vorbereiten.
Ein anderer `itdesign`-PR B und ein Kontrollfall für `themattcode` haben je eine weitere
offene Entscheidung. A und B einmal mit gleicher PR-Nummer in verschiedenen
Zielrepositories und einmal mit verschiedenen PR-Nummern im selben Repository
anlegen. In beiden Konstellationen nur A schließen, jeweils mit und ohne Merge.
Nach dem nächsten erfolgreichen Abgleich
bei laufendem Dienst bzw. nach Wiederverbindung alle zulässigen Ansichten und
Zähler gemäß LF-21 prüfen. Maßgeblich ist der bestätigte PR-Status, unabhängig
von der 24-Stunden-Erinnerung an eine ausstehende Freigabe.

| Stand bei verlässlicher Übersicht | `itdesign` | `themattcode` | Gesamt |
|---|---:|---:|---:|
| Vorher oder bei fehlgeschlagener Statusabfrage | 3 | 1 | 4 |
| Bestätigter Merge von A | 1 | 1 | 2 |
| Bestätigte Schließung von A ohne Merge | 1 | 1 | 2 |
| Nach Wiederöffnung mit einem neuen Vorschlag A3 | 2 | 1 | 3 |

- **Beide Schließungsarten** · A1 und A2 verschwinden aus allen offenen
  Ansichten. Die Kontrollentscheidungen bleiben unverändert. In der Laufakte
  je einen Entwertungsnachweis für A1 und A2 mit richtiger Projekt-, PR- und
  Vorschlagszuordnung prüfen. Nach erneutem Abgleich und ausdrücklichem
  Dienstneustart dieselben Nachweise und Zähler prüfen. Vor und nach Neustart
  bleibt B offen, seine Entscheidung unverändert und ohne Entwertungsnachweis.
  Keine doppelte
  Entwertung. Verspätete Zustimmungen zu A1 und A2 einzeln vor und nach
  Neustart einspielen. Beide bleiben wirkungslos. Keine Nacharbeit oder
  GitHub-Schreibaufrufe.
- **Arbeitsort** · Ohne Merge Worktree samt Dateien behalten. Nur bei
  bestätigtem Merge und erfüllten Bedingungen aus T-20 den eigenen Worktree
  einmalig entfernen. Branch und Laufakte mit Nachweisen bleiben immer erhalten.
- **Abfragefehler** · Vor Bestätigung in beiden Varianten die Statusabfrage
  scheitern lassen. Alle Vorschläge bleiben offen. Kein Entwertungsnachweis
  und keine Bereinigung. Bis zur
  Klärung trotz Zustimmung weder Umsetzung noch Veröffentlichung. Erst nach
  erfolgreichem Abgleich den bestätigten Fall wie oben behandeln.
- **Wiederöffnung** · Nach bestätigter Schließung ohne Merge denselben PR A
  mit unverändertem Head wieder öffnen. A1 und A2 bleiben entwertet, auch
  nach Dienstneustart. Einen geänderten, weiterhin begründeten Hinweis im
  Auftrag neu bewerten und als eigenständigen Vorschlag A3 vorlegen. Alte
  Zustimmungen zu A1 und A2 erneut vor und nach Neustart einspielen. A3 bleibt
  offen, die beiden Nachweise bleiben unverändert. Erst ausdrückliche Zustimmung
  zu A3 erlaubt dessen Umsetzung nach T-16 und T-17.
