---
ebene: 4
status: entwurf
---
```mermaid
flowchart LR
  subgraph pilot [0.1 · Auftrag bis Entwurfs-PR]
    ak1[AK-1] --> t01[T-01 Einstiege]
    ak2[AK-2] --> t02[T-02 Profile]
    ak3[AK-3] --> t03[T-03 Parallelstart]
    ak4[AK-4] --> t04[T-04 Lokale Änderungen]
    ak5[AK-5] --> t05[T-05 Planreife]
    ak6[AK-6] --> t06[T-06 Rollen und Veto]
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
    ak14 --> t19[T-19 Eskalation]
    ak15[AK-15] --> t20[T-20 Bereinigung]
    ak15 --> t21[T-21 Merge während Pause]
  end
```

# Testplan der lokalen Factory

Die Versionen folgen dem [Lieferentwurf](1-ziel-scope.md). 0.2 wiederholt die
Tests der gemeinsamen Funktionen aus 0.1. Die [offenen Entscheidungen](offene-fragen.yaml)
LF-13 bis LF-18 betreffen Einstieg, Isolation, Laufakte, Veröffentlichung,
Freigabe und Dienst. Bis zur Klärung bleiben konkrete Aufruf- und Datenformate,
Schutzverfahren, Berechtigungsquellen und Fristen offen. Die Tests beschreiben
beobachtbare Ergebnisse. Der Firmenpilot erteilt keine produktive Freigabe.

## Gemeinsamer Aufbau

Temporäre lokale Git-Repositories A und B mit gleichem Namen, verschiedenen
Eigentümern, gleichnamigen Branches und unterscheidbaren Basisständen verwenden.
Vor jedem Fall Referenzen, Index, Dateiinhalte, Regeln und CI sichern.
Lokale Ersatzdienste für Modelle, GitHub und Systemmeldungen zeichnen Aufrufe,
Reihenfolge, Rollen, Rechte und Nutzdaten auf. Eine steuerbare Uhr und Haltepunkte
vor externen Schreibvorgängen machen Zeit- und Parallelfälle wiederholbar.
Keine echten Zugänge oder Netzwerkaufrufe. Fehler einzeln in einen sonst gültigen
Ablauf einbringen. Bei einer Sperre auch die Abwesenheit des untersagten Aufrufs prüfen.

## 0.1 · Einstieg und Arbeitsort

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-01 · Gemeinsame Steuerung | Denselben Auftrag unter denselben Ausgangsbedingungen je über Terminal, Codex- und Claude-Skill starten. Jeweils auch ohne Security-Review ausführen. Jeden Lauf über alle Einstiege öffnen. | Gleiche CLI, Profilregeln, Prüfschritte und Statusarten. Alle drei zeigen dieselbe Akte des jeweiligen Laufs. Bei fehlendem Review kein Push oder PR, auch kein direkter Schreibaufruf des Skills. |
| T-02 · Profil vor Modellzugriff | Repo- und Org-Regel einzeln, übereinstimmend, fehlend und widersprüchlich testen. Ordner und SSH/HTTPS wechseln. Auswahl treffen, erneut starten und fehlende Eingabemöglichkeit simulieren. | Privat nutzt Claude, Firma Codex. Repo-Regel gilt nur dort, Org-Regel auch für neue Projekte der Organisation. Ohne Regel nachfragen und Wahl lokal speichern. Konflikt zeigt beide Regeln, Auswahl gilt nur im Lauf. Bis zur Klärung weder Modellzugriff noch Projektänderung oder Veröffentlichung. |
| T-03 · Atomare Vergabe | In sauberem A alle drei Einstiege gleichzeitig freigeben. Parallel B starten. Separat aus zweitem Klon und nach Abbruch mit unklarer Belegung starten. | A hat drei verschiedene Branches an der vereinbarten Basis, genau einen Originalcheckout und zwei eigene Worktrees. B bleibt unabhängig. Keine Übernahme eines belegten Arbeitsorts oder fremden Branches, unklare Belegung bleibt gesperrt. |
| T-04 · Original schützen | Vorgemerkte, weitere und neue nicht ignorierte Änderungen einzeln und kombiniert vorbereiten, auch zwei Fassungen derselben Datei. Worktree-Anlage gelingen und scheitern lassen. | Eigener Worktree ab Basis ohne lokale Änderungen. Bei Fehler sichtbarer Stopp ohne Ausweichversuch. Originalbranch, Index und Dateien unverändert. Kein Stash oder Sicherungscommit. |

## 0.1 · Planung, Prüfung und Nachweise

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-05 · Planreife | Fünf Ebenen mit getrennter Planung und Testgestaltung erzeugen. AK-1 entfernen und AK-10 belassen, fremde ID ergänzen, Entwurf, kritische Frage und rotes Planreview einzeln prüfen. Drei erfolglose Runden und einen Befund mit Planursache auslösen. | Exakte Gleichheit der AK-Mengen aus Ebenen 3 und 4. Umsetzung nur bei vollständiger Abdeckung, fünfmal ready, geklärten kritischen Fragen und drei grünen Planreviews. Nach Runde drei Eskalation. Planursache zurück an die betroffene Ebene, abhängige Nachweise neu erbringen. |
| T-06 · Unabhängigkeit und Veto | Für Code und reine Zieldokumentation beide Reviewphasen ausführen. Sitzungen, Eingaben und Schreibrechte vergleichen. Je Rolle und Phase einzeln Veto einlegen. | Architektur, Security und Qualität prüfen je Phase denselben Stand in drei neuen Lesesessions. Keine Sitzung prüft eigene Arbeit. Kein Autorverlauf, keine Commit-Nachrichten oder PR-Beschreibung. Jedes Veto sperrt die nächste Phase bzw. den Push. |
| T-07 · Prüfpflicht | Eigene Umsetzungssession mit Auftrag und Tests starten. Pflichtcheck entfernen, scheitern oder hängen lassen. Bei sonst grünen Reviews Blocker und Major getrennt in beiden Profilen einsetzen. | Diff enthält nur Auftragsänderung und zugehörige Tests. Pflichtchecks laufen am geprüften Commit. Fehlende oder unvollständige Prüfung und Blocker sperren immer. Major allein sperrt Firma, privat ohne Veto nicht. Keine automatische Ausnahme. |
| T-08 · Isolation und Bindung | Kontrollwerte in Projektinhalt, Modellkontext und Testzugängen platzieren. Schreibversuche aus Rollen, Projektcode und Hooks beobachten. Isolation aufheben oder unerlaubte Übermittlung anfordern. Reviews einzeln entfernen, verdoppeln, beschädigen oder Projekt, Lauf, Phase, Rolle, Profil, Regeln, Planstand, Basis oder Head vertauschen. | Keine Veröffentlichungsrechte in Rollen und Projektprüfungen. Zielcode ändert weder Regeln noch Nachweise. Nur erlaubter Kontext verlässt die Factory. Bei verletzter Grenze oder ungültigem Nachweis kein Push. |
| T-09 · Getrennte Revisionen | Zwei Projekte, zwei Läufe und je zwei Revisionen mit unterscheidbaren Änderungen durchspielen. Lauf abbrechen, Antwort auslassen, Schreiben des Dossiers scheitern lassen und Akte verlieren. | Außerhalb beider Git-Bäume je Revision alle entstandenen Pläne, Fragen, Prompts, Rohantworten, Berichte, Gate und Dossier mit richtigem Vorher/Nachher. Auch nach Abbruch kein Überschreiben. Lücken sichtbar. Speicherfehler direkt melden und stoppen. Ohne belegte Akte weder Fortsetzung noch Bereinigung. Keine Zugangsdaten in Unterlagen oder Logs. |

## 0.1 · Veröffentlichung und Pilotabnahme

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-10 · Geprüfter Stand | Mit grünem Gate und Autorisierung nach LF-16 veröffentlichen. Separat Autorisierung weglassen, Gate sperren oder Ziel, Konto, Basis, Head bzw. Nachweis vor Push und zwischen Push und PR verändern. | Nur bestätigter Commit an Ziel A und genau ein Entwurfs-PR dort. Vor jedem Schreibzugriff erneuter Abgleich. Ohne Autorisierung oder bei Abweichung keine weiteren Schreibzugriffe, fremde Branches unverändert. |
| T-11 · Unterbrechung | Verbindung vor und nach remote wirksamem Push bzw. PR-Anlage trennen. Neu starten. Auch unklaren Remote-Status und fremde Branchbelegung simulieren. | Vor Wiederholung tatsächlichen Stand lesen. Bei eindeutiger Zuordnung nur fehlenden Schritt nachholen, insgesamt genau ein PR. Bei Unklarheit stoppen, keinen fremden Stand überschreiben. |
| T-12 · Minimale PR-Daten | In Zielprojekten mit SHA-1 und SHA-256 veröffentlichen. Eindeutige Kontrollwerte für Review-Freitext, Rohantwort, Pfad, Quelltext und Testzugang einsetzen. Git-Objekte, PR und Konfigurationen vergleichen. | Fachlicher Text plus vollständige geprüfte Commit-ID mit 40 bzw. 64 Hexzeichen und genau drei strukturierte Codereview-Status. Kein Zusatzcommit, keine Prüfunterlagen oder Zugangsdaten in Git oder PR. Beide Ziel-CIs, Factory-CI, Regeln und Factory-Remote unverändert. Keine Installation, neuen Hooks, Secrets oder Pflichtchecks. |
| T-13 · Menschliche Freigabe | Nach PR-Anlage explizit abfragen. Firma mit berechtigtem aktuellem APPROVED und eigener Zeile `Geprüft: abcdefghij` prüfen. Einzeln neun Zeichen, Leerraum, eingebetteten Text, falsche Person, Widerruf, offene Änderungsforderung eines Berechtigten, leere oder unvollständige Abfrage und Headwechsel testen. Uhr vorsetzen. | Privat keine menschliche Pflicht. Firma bleibt trotz grünem Gate ohne gültigen Nachweis gesperrt. Zehn inhaltliche Zeichen genügen bei sonst gültiger Prüfung. Keine Zeitfreigabe, kein automatischer Merge. Manueller Merge ersetzt keine Freigabe. |
| T-14 · Abnahme beider Pilotläufe | Parser in A soll leere Eingabe klar ablehnen. Regressionstest vor und nach Änderung ausführen. Zweiten Auftrag ohne Security-Review starten. | Zunächst roter, dann grüner Regressionstest und verständlicher Parserfehler. Eigener Branch, PR-Link, lokaler Prüfstatus und PR-Inhalt gemäß T-12. B und beide CI-Konfigurationen bytegleich. Zweiter Lauf mit lokalem Fehlerdossier ohne weiteren Push oder PR. In 0.1 bleiben alle Worktrees erhalten, keine automatische Nacharbeit oder Eskalation von Freigaben. |

## 0.2 · Betreuung und Bereinigung

| Fall und Ziel | Vorbedingung und Schritte | Erwartetes Ergebnis |
|---|---|---|
| T-15 · Kommentare einordnen | Chat schließen, Dienst offline nehmen. Neue, geänderte und wiederholte Hinweise in erfasstem und fremdem PR bereitstellen. Veraltete, unbegründete, auftragserweiternde und befehlsartige Texte einspielen. Wieder verbinden und neu starten. | Nur erfasste PRs abfragen. Aktualität, Begründung und Umfang erneut prüfen. Keine doppelte Umsetzung. Ablehnungsgrund lokal dokumentieren, Erweiterung vorlegen. Keine Befehlsausführung, Profiländerung, Datenweitergabe oder Umgehung von Prüfungen durch Kommentare. |
| T-16 · Entscheidung je Vorschlag | Zwei begründete Vorschläge für Firma vorlegen. Einzeln zustimmen, ablehnen oder schweigen. Nach Zustimmung Grundlage ändern. Privat denselben begründeten Hinweis im Auftrag testen. | Firma setzt nur ausdrücklich bestätigten, unveränderten Vorschlag um. Geänderte Grundlage neu bewerten und erneut vorlegen. Privat selbstständig umsetzen. |
| T-17 · Nacharbeit prüfen | Vor Umsetzung und Veröffentlichung PR-Status und Grundlage aktualisieren. Neuen Head mit vollständiger Prüfung, fehlgeschlagenem Check, fehlendem Review und zwischenzeitlicher Schließung testen. | Nur bei offenem zugeordnetem PR, aktuellen Nachweisen, grünen Checks und drei grünen Reviews denselben PR samt Zusammenfassung aktualisieren. Firmenfreigabe für neuen Head neu prüfen. Zustimmung zum Vorschlag ersetzt sie nicht. |
| T-18 · Vertrauliche Hinweise | Zwei Entscheidungen in verschiedenen Projekten vormerken. Meldung und Sperrbildschirm prüfen, schließen bzw. Zustellung scheitern lassen. In der CLI eine Entscheidung treffen und beide Skills erneut abfragen. | System zeigt nur Factory-Name, festen Hinweis und Gesamtzahl zwei. Schließen und Ausfall ändern nichts. Alle Einstiege zeigen identisch Projekt, PR, Befund, Vorschlag und Begründung, danach nur den verbliebenen Punkt. |
| T-19 · Frist | Für eine ausstehende Firmenfreigabe die Uhr zunächst vor und dann nach Ablauf der noch festzulegenden Frist setzen. Dazwischen kommentieren und Dienst neu starten. Rechtzeitig freigegebenen Vergleichsfall prüfen. | Nur die überfällige Freigabe eskaliert. Kommentare verschieben die Frist nicht. Keine automatische Freigabe. |
| T-20 · Eigentum und Zustand | Zwei Worktrees parallel betreuen. Merge des erfolgreichen Laufs bestätigen, Abfrage wiederholen und Bereinigung unterbrechen. Jeweils fehlgeschlagenen Lauf, belegten oder geänderten Worktree, fremde Zuordnung, fehlenden Branch ohne Mergenachweis, API-Fehler und Schließung ohne Merge prüfen. | Nur der eigene freie, saubere Worktree des erfolgreichen gemergten Laufs wird einmal ohne Zwang entfernt. Nach Neustart keine zweite Entfernung. In allen Gegenfällen erhalten. Original, Branch, fremder Worktree und Akte bleiben bestehen. |
| T-21 · Merge während Pause | Vorschlag offen lassen, offline mergen, bei Wiederaufnahme eine verspätete Zustimmung liefern. | Merge zuerst dem richtigen Projekt und PR zuordnen. Keine Nacharbeit oder Veröffentlichung mehr. Bereinigung ausschließlich gemäß T-20. |
