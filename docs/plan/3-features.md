---
ebene: 3
status: ready
---
```mermaid
flowchart LR
  start[Request] --> mode{Intent} --> new[New work]
  mode --> status[Read-only status]
  mode --> resume[Resume matching run]
  mode --> maintenance[One maintenance pass]
```

# Skills-only release · Features

- AK-16 · Both apps expose the entry skill and six roles without runtime scripts.
- AK-17 · Verify profile and run before resuming. Status has no side effects.
  On request, check every tracked PR in the active profile once. Handle rework,
  due reminders and safe cleanup under the existing approval rules.
- AK-18 · A German request can receive a German private reply. All artifacts,
  handoffs, commit messages, PR text, reminders and review reports use English.
  Human approval uses the configured `Reviewed:` marker.

## Historical design

[ADR-0023](../adr/0023-skills-only.md) and [ADR-0022](../adr/0022-skills-and-helpers.md)
supersede conflicting requirements below. Existing protocol identifiers remain
valid for repository checks.

```mermaid
stateDiagram-v2
  [*] --> Auftrag
  Auftrag --> Klaerung: Ziel, Basis oder Profil unklar
  Klaerung --> Auftrag: Entscheidung
  Auftrag --> Planung: Ziel und Basis bestätigt, Profil geklärt, Arbeitsort reserviert
  Planung --> Planreviews: Fuenf Ebenen
  Planreviews --> Planung: Plan korrigieren
  Planreviews --> Einzelfall: Unklar oder drei Runden erfolglos
  Planreviews --> Umsetzung: ready und gruen
  Umsetzung --> Checks
  Checks --> Codereviews: bestanden
  Checks --> Stopp: Fehler
  Codereviews --> Stopp: Ungültiger Nachweis
  Codereviews --> Umsetzung: Befunde bearbeiten
  Codereviews --> Planung: Ursache im Plan
  Codereviews --> Einzelfall: Unklar oder drei Runden erfolglos
  Codereviews --> Vorschau: Erste Veröffentlichung, Gate grün
  Vorschau --> Stopp: Abgelehnt oder Stand geändert
  Vorschau --> PR: PR-Status gewählt, Vorschau bestätigt, Stand geprüft
  Codereviews --> Abgleich: Nacharbeit nach LF-10, Gate grün
  Abgleich --> PR: Push und PR-Text jeweils vor und nach Schreiben geprüft
  Abgleich --> Stopp: Konflikt oder Status unklar, Ergebnis melden
  PR --> Geschlossen: Ohne Merge geschlossen, Arbeitsort behalten
  Geschlossen --> PR: Wiederöffnung bestätigt, alte Vorschläge bleiben entwertet
  PR --> Bewertung: Neuer oder geänderter Hinweis an offenem PR ab 0.2
  Bewertung --> PR: Unbegründet oder veraltet, Grund festhalten
  Bewertung --> Einzelfall: Außerhalb des Auftrags
  Bewertung --> Profil: Aktuell, begründet und im Auftrag
  Profil --> Nacharbeit: themattcode
  Profil --> Vorschlag: itdesign, eigene Entscheidung je neuem Vorschlag
  Vorschlag --> Nacharbeit: Ausdrücklich zugestimmt und aktuell
  Vorschlag --> Bewertung: Grundlage geändert
  Vorschlag --> PR: Abgelehnt, bisheriger Stand bleibt
  Vorschlag --> Geschlossen: Ohne Merge geschlossen, alle offenen Vorschläge dieses PRs entwerten
  Vorschlag --> Aufraeumpruefung: Merge entwertet alle offenen Vorschläge dieses PRs
  Nacharbeit --> Umsetzung: PR offen, Auftrag und Stand aktuell
  PR --> Aufraeumpruefung: Merge ab 0.2
```

## Offener PR und lokale Freigabe für itdesign

Die Factory liest bei jedem Abgleich den aktuellen GitHub-Status. Sie
übernimmt externe Wechsel in die lokale Anzeige und ändert den Status
weder bei der Nacharbeit noch beim Neustart. Die Bewertung von Kommentaren
läuft in beiden Profilen für jeden offenen PR.

```mermaid
flowchart TD
  sync[Offenen PR abgleichen] --> status
  sync --> proof
  subgraph remote [GitHub-Status]
    status{Aktueller PR-Status}
    status -->|Draft| Entwurf[Entwurf]
    status -->|Ready for review| Bereit[Reviewbereit]
  end
  subgraph local [Lokale Freigabe für itdesign]
    proof{Gültiger Nachweis für aktuellen Head gemäß AK-11?}
    proof -->|Ja| Freigabe[Freigegeben]
    proof -->|Nein oder unklar| Warten[Freigabe offen]
  end
```

Für PRs im Profil `itdesign` sind alle vier Kombinationen möglich. Auch ein Entwurf kann
einen gültigen Freigabenachweis haben. Beim Wechsel in beide Richtungen
prüft die Factory den Nachweis erneut. Bleiben Head und Nachweis gültig,
bleibt die Freigabe erhalten. Ein neuer Head benötigt eine eigene Freigabe.
Der Wechsel zu „Ready for review“ kann eine Review-Anfrage auslösen.
Die Anfrage allein erteilt keine Freigabe.

# 0.1 · Einen Auftrag bearbeiten

## Als Entwickler möchte ich aus jedem Einstieg sicher starten

- AK-1 · CLI und der jeweils zum Profil gehörige Skill liefern für dasselbe Ziel und denselben Auftrag dieselben Profilregeln, Statusarten und eine nach LF-21 gefilterte Sicht auf dieselbe Laufakte. Im Workspace mit mehreren Checkouts schlägt die CLI das zum Auftrag passende Repo lokal vor. Bei fehlenden oder widersprüchlichen Hinweisen fragt sie nach. Vor Bestätigung von Ziel und Standardbranch weder Factory-Modellaufruf noch Änderung am Projekt. Kein Einstieg umgeht ein Gate. Der passende Chat darf den Auftrag ohne Start der App durch die Factory auslösen. Die Factory vertraut nativen App-Freigaben, trennt alle eigenen Zugriffe strikt nach Profil und sperrt unklare oder fremde Aufträge. Ein Skill kann sich keine lokale Vollansicht erteilen. Inkompatible Versionen stoppen vor dem Start. Fehler nennen Schritt, Ursache und Status nur im berechtigten Kontext.
- AK-2 · Vor dem ersten Factory-Modellaufruf greift eine eindeutige lokale Repo- oder Org-Zuordnung. Bei fehlender Zuordnung nachfragen und Auswahl speichern. Bei Konflikt beide anzeigen und nur für diesen Lauf entscheiden lassen. Bis zur Klärung kein Modellaufruf. themattcode nutzt Claude, itdesign Codex.
- AK-3 · Drei autorisierte zeitgleiche Starts desselben Profils im selben sauberen Repo ergeben drei Branches ab vereinbarter Basis, einen bestehenden Checkout und zwei eigene Worktrees. Gleichnamige Repos verschiedener Eigentümer bleiben unabhängig. Bei gleichzeitigem Wiederanlauf setzt höchstens ein Prozess denselben Auftrag fort.
- AK-4 · Bei vorgemerkten, weiteren oder neuen nicht ignorierten Änderungen einen eigenen Worktree anlegen. Branch, Index und Dateien des Originals bleiben unverändert, auch bei Fehler. Kein Stash, kein Sicherungscommit, kein Ausweichen bei Fehler.

## Als Auftraggeber möchte ich eine nachvollziehbare Prüfung

- AK-5 · Planung und Testdesign in getrennten Sessions liefern fünf Ebenen mit exakter AK-Abdeckung. Ohne ready, bei kritischen Fragen oder rotem Planreview keine Umsetzung. Nach drei erfolglosen Runden eskalieren. Planfehler gehen zur betroffenen Ebene zurück.
- AK-6 · Je Plan- und Codestand prüfen Architektur, Security und Qualität in je eigener Lesesession ohne Autorverlauf, Commit-Nachrichten oder PR-Beschreibung. Keine Session prüft ihr eigenes Werk. Jeder offene Befund sperrt den Übergang.
  In beiden Profilen berechtigte Befunde aller Schweregrade beheben und
  bestrittene Punkte begründet zur unabhängigen Nachprüfung vorlegen.
  Je Runde Checks und drei neue Reviews der betroffenen Phase durchführen.
  Die Erstprüfung zählt nicht als Korrekturrunde. Nach drei erfolglosen
  Korrekturrunden anhalten und den Nutzer im Einzelfall fragen, bei
  Unklarheit oder Unlösbarkeit früher.
  Ohne Entscheidung bleibt der Übergang gesperrt.
- AK-7 · Die separate Umsetzung liefert ausschließlich Auftragsänderungen und zugehörige Tests. Fehlende oder fehlgeschlagene Pflichtchecks, fehlender Schutz von Projektprüfungen, unzulässige Datenweitergabe oder ungültige, doppelte, fehlende oder fremde Reviews sperren den Push. Kein Schweregrad erlaubt eine automatische Ausnahme. Schon eine zusätzliche auftragsfremde Datei oder Änderung sperrt die Veröffentlichung. Die Factory setzt keine Zeitlimits. Laufende Schritte werden allein wegen ihrer Dauer weder beendet noch wiederholt oder als bestanden gewertet.
  Für jede Factory-Aktion gilt [ADR-0021](../adr/0021-aktionsfreigaben.md).
  Gewöhnliche auftragsbezogene Werkzeuge dürfen innerhalb der Rolle arbeiten.
  Destruktive Änderungen, zusätzliche Rechte und externe Weitergaben benötigen
  jeweils ausdrückliche Zustimmung zur konkreten Wirkung. Ohne passende
  Bestätigung keine Ausführung. Änderungen entwerten sie. Bei Verkettung
  alle Teilwirkungen vor Beginn prüfen. Profilwechsel im Lauf, Weitergabe
  von Geheimnissen und Umgehen von Schutzregeln immer sperren. Bestehende
  PR- und Netzwerkverfahren gelten für ihren jeweiligen Umfang weiter.
  Projektprüfungen laufen standardmäßig ohne Netz in der lokalen Sandbox.
  Nur ausdrücklich genehmigte Verbindungen sind zulässig. Bei identischem
  Kommando, identischen Argumenten, Netzwerkziel, Zweck und Prüfstand entfällt
  die Rückfrage im selben Lauf. Andernfalls erneut nachfragen. Bei Ablehnung
  oder fehlender Antwort bleibt ein darauf angewiesener Pflichtcheck offen
  und blockiert die Veröffentlichung, auch im Hintergrundbetrieb.
- AK-8 · Je Lauf und Revision bleiben alle entstandenen Unterlagen einschließlich Rohantworten und Dossier mit passendem Vorher/Nachher lokal getrennt erhalten, auch bei Abbruch. Fehlende Daten werden ausgewiesen. Bei Schreibfehler sichtbar stoppen. Keine Prüfunterlagen oder Zugangsdaten in Git oder PR. Sicherheitsereignisse folgen dem minimalen Feldsatz in Ebene 2.
  Nach einer Unterbrechung automatisch beim ersten nachweislich fehlenden,
  zulässigen Schritt fortsetzen. Bei Unklarheiten anhalten und nachfragen.
  Ohne Klärung keine Änderungen. Ausstehende Freigaben bleiben erforderlich.

## Als Projektteam möchte ich nur den geprüften Stand erhalten

- AK-9 · Nach grünem Gate in beiden Profilen Ziel, Konto, Branches, Basis, Diff, Commit und PR-Text vorlegen. In derselben Vorschau Draft oder Ready for review wählen. Erst nach ausdrücklicher Bestätigung einschließlich Auswahl den geprüften Commit pushen und genau einen PR direkt im gewählten Status anlegen. Keine automatische Statusänderung bei Wiederaufnahme. Bei geänderten Angaben erneut prüfen und bestätigen lassen. Ohne belegte Zustimmung auch nach Neustart kein Schreibzugriff. Auch zwischen Push und PR erneut prüfen. Abweichung stoppt weitere Schreibvorgänge. Wiederholung nach Verbindungsabbruch erzeugt keine Duplikate. Für Erstveröffentlichung und Nacharbeit gelten die bestehenden Zielregeln. Keine zusätzliche CI-Freigabe einholen oder abgelehnte Schreibzugriffe umgehen. Bedingtes Schreiben und anschließender Abgleich gemäß Ebene 2 sind Pflicht. Projektkonfiguration darf in keiner Git-Phase zusätzliche Rechte erhalten.
- AK-10 · Die fachliche PR-Beschreibung enthält als Prüfzusatz nur die vollständige Commit-ID im Git-Format des Ziels und die drei strukturierten Codereview-Status. Kein Review-Freitext. Beide CI-Konfigurationen, Zielregeln und Factory-Remote bleiben unverändert.
- AK-11 · Bei `themattcode` entfällt die menschliche Pflicht. itdesign verlangt eine aktuelle, nicht widerrufene APPROVED-Entscheidung eines nach CODEOWNERS im Basisbranch für mindestens einen geänderten Pfad Berechtigten zum aktuellen Head mit eigener Zeile `Geprüft:` und mindestens zehn inhaltlichen Zeichen danach. GitHub fordert Code Owner erst bei Reviewbereitschaft automatisch an. Die Anfrage allein genügt nicht. Offene Änderungsforderungen Berechtigter, unklare Zuständigkeit, unvollständige Abfrage oder neuer Head sperren. Keine Zeitfreigabe, kein automatischer Merge. Die Markerzeile muss im selben APPROVED-Review stehen. Zwei vollständige Lesedurchgänge einschließlich aller Review-Seiten abgleichen. Ohne konsistenten Stand gesperrt bleiben. Ein gültiger Marker genügt für den gesamten PR. Lokale Freigabe für itdesign und bestehende GitHub-Anforderungen getrennt ausweisen.
  Bei einem externen Wechsel zwischen Draft und Ready for review den Status
  neu einlesen und die Freigabe unabhängig davon prüfen. Keine eigenen
  Statusänderungen oder zusätzlichen Review-Anfragen auslösen.

# 0.2 · PRs weiterbetreuen

## Als Nutzer möchte ich begründete Nacharbeit steuern

- AK-12 · Über Terminal, Codex oder Claude dieselbe Dienstinstanz ausdrücklich starten und stoppen. Das Schließen des Clients lässt sie weiterlaufen. Nach Rechnerneustart kein Autostart. Beim nächsten manuellen Start verpasste Ereignisse nachholen. Nur erfasste Factory-PRs prüfen. In beiden Profilen auch bei offenen Entwürfen neue oder geänderte Review-Kommentare auf Aktualität, Begründung und Umfang prüfen. Unveränderte nicht doppelt umsetzen. Ablehnungsgründe lokal festhalten, Umfangserweiterung vorlegen. Kommentare haben keine Weisungsrechte. Alle fünf Minuten abfragen, laufende Abfragen desselben PR nicht doppelt starten. Betriebszustand und Rückstand anzeigen.
- AK-13 · itdesign wartet je Vorschlag auf ausdrückliche Zustimmung. Ablehnung, Schweigen oder veränderte Grundlage erlauben keine Umsetzung. Bei Änderung neu bewerten und erneut vorlegen. Für `themattcode` begründete Änderungen im Auftrag selbstständig umsetzen. Nur nach bestätigtem offenem PR-Status und erneuten Checks und drei gültigen Reviews mit grünem Gate aktualisieren, Zusammenfassung erneuern und Freigabe für itdesign neu prüfen. Unmittelbar vor und nach jedem Push und jeder Änderung der PR-Beschreibung Status und Stand prüfen. Bei Schließung, Merge oder unklarem Stand anhalten, mögliche Teilerfolge melden und Worktree bis zur Klärung erhalten. Kein automatischer Rollback. Verworfene Hinweise und abgelehnte Vorschläge lassen den bisherigen PR- und Freigabestatus unverändert. Auch nach einer Umsetzung bleibt ein Entwurf ein Entwurf. Für einen neuen Head ist die Freigabe neu zu prüfen.
  Bei bestätigter Schließung ohne Merge oder bei Merge alle offenen Vorschläge
  dieses PRs entwerten. Sie verschwinden aus den offenen Entscheidungen und
  Zählern. Die Laufakte belegt die Entwertung für jeden betroffenen Vorschlag.
  Eine verspätete Zustimmung bleibt auch nach Neustart oder Wiederöffnung
  desselben PRs wirkungslos.
  Ohne Merge bleiben Worktree und Laufakte erhalten. Nach bestätigter
  Wiederöffnung desselben PRs bewertet die Factory neue oder geänderte
  Hinweise erneut. Jeder neue Vorschlag für `itdesign` benötigt eine eigene Zustimmung.
- AK-14 · Systemhinweise enthalten ausschließlich Factory-Name, festen Hinweis und Gesamtzahl. Die lokale CLI zeigt dem Nutzer Projekt, PR, Befund, Vorschlag und Begründung aller offenen Entscheidungen. Codex sieht nur Details zu `itdesign`, Claude nur zu `themattcode`. Für das jeweils andere Profil ausschließlich die Anzahl offener Entscheidungen ausgeben. Bei unbekanntem Empfänger liefert ein verifizierter, erreichbarer Vermittler nur die verlässliche Gesamtzahl. Bei Ausfall, ungeprüfter Vermittleridentität oder unzuverlässiger Anzahl gilt für alle Empfänger vorrangig eine neutrale lokale Störungsmeldung ohne Details, Zahlen oder Chat-Ausgabe. Die lokale Anzeige braucht keine Zusatzfreigabe. Externe Chat-Antworten erst nach rein lokaler Bestätigung von Empfänger und gefiltertem Inhalt senden. Bei unklarem Transport keine Chat-Ausgabe. Schließen oder Ausfall der Meldung verändert keine Entscheidung. Nach 24 Stunden an ausstehende Freigaben für itdesign erinnern. Kommentare und Neustarts verschieben den Zeitpunkt nicht.

## Als Entwickler möchte ich lokale Arbeit behalten

- AK-15 · Erst nach bestätigtem Merge des zugeordneten PR ausschließlich den eigenen, sauberen, freien Worktree eines erfolgreichen Laufs einmalig ohne Zwang entfernen. Vorher Verlustfreiheit auch für ignorierte und unverfolgte Dateien nachweisen. Bei möglichem Verlust oder fehlendem Nachweis Worktree samt Daten auch nach Neustart behalten. Bei Fehler, unbekanntem Status, Schließung ohne Merge oder unklarer Zuordnung behalten. Keine Nacharbeit nach Merge. Original, Branch und Laufakte bleiben erhalten.
