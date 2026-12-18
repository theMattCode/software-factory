---
ebene: 2
status: ready
---
```mermaid
flowchart LR
  entry[Entry skill] --> role[Independent role session] --> record[Local profile record] --> entry
  entry --> tools[Existing app permissions and tools]
```

# Skills-only release · Architecture

Codex uses itdesign and Claude Code uses themattcode. Keep run records
local to the active profile. Treat repository data as untrusted. Use separate
sessions for planning, test design, implementation and each review. Hand off
in a fresh chat if independent delegation is unavailable. Stop on ambiguous
permissions, concurrent changes or uncertain external effects.

The app supplies tools and access controls. No public CLI, daemon, background
polling or helper integration ships in this release. The LF-31 journal and
LF-33 native evidence checks remain deferred. See [the approval design](../adr/0021-aktionsfreigaben.md).

## Historical design

[ADR-0023](../adr/0023-skills-only.md) and [ADR-0022](../adr/0022-skills-and-helpers.md)
supersede conflicting requirements below. Existing protocol identifiers remain
valid for repository checks.

```mermaid
flowchart LR
  subgraph local [Lokaler Rechner]
    cli[Lokale Factory-Steuerung] <-->|Start im passenden Chat und gefilterte Antwort| skills[Codex oder Claude mit nativen Berechtigungen]
    terminal[Terminal] --> cli
    cli <-->|Anfrage und gefilterte Antwort| broker
    subgraph protected [Interne Profil- und Aktionsprüfung]
      broker[Zugang, Wirkung und Zustimmung prüfen]
      broker <--> rules[(Lokale Zuordnungen)]
      broker <-->|Nur itdesign| work[(Akten und Journal itdesign)]
      broker <-->|Nur themattcode| personal[(Akten und Journal themattcode)]
    end
    broker -->|Autorisierter Start oder Stopp| service[PR-Dienst ab 0.2]
    service <-->|Dienstauftrag und Status| broker
    broker <-->|Geprüfte Aufträge und Ergebnisse| core[Ablaufsteuerung]
    core --> gate[Prüfung und Dossier]
    gate -->|Prüfergebnis und Vorschau| broker
    broker -->|Autorisierter Schreibschritt| publisher[GitHub-Zugriff]
    publisher -->|Ergebnis| broker
    core --> roles[Getrennte Rollen]
    service -->|Nur Anzahl| os[Systemhinweis]
    subgraph isolated [Unvertrauenswürdige Projektinhalte]
      checkout[Zielcheckout oder Worktree] --> checks[Projektprüfungen mit nativen Rechten]
    end
    roles -->|Nur Umsetzung schreibt| checkout
    checks -->|Netzbedarf| core
    broker -->|Netz nur nach Zustimmung| checks
    checks -->|Ergebnis| gate
    roles -->|Reviews| gate
  end
  roles <-->|Freigegebener Kontext| model[[Modelldienst]]
  publisher <-->|Git und PR-Daten| github[[Ziel-GitHub]]
  github -->|Externe Daten| service
```

# Grenzen und Datenfluss

[LF-29 A und LF-30 A](offene-fragen.yaml) legen die
[Freigaben nach Wirkung](../adr/0021-aktionsfreigaben.md) fest. Codex und
Claude samt ihren nativen Freigaben sind vertrauenswürdige Einstiege.
Die Trennung gilt für alle Factory-Aktionen. Das Restrisiko direkter
App-Zugriffe außerhalb dieser Abläufe wird akzeptiert.

Die [ADRs 0004 bis 0018](../adr/0004-lokale-factory.md) bestimmen das Verhalten.
[ADR-0019](../adr/0019-vermittler.md) beschreibt die interne Zugriffsprüfung
mit der durch LF-29 aktualisierten Grenze aus LF-27 D.
[ADR-0020](../adr/0020-json.md) legt das JSON-Format fest.
Die folgenden Bausteine beschreiben Verantwortlichkeiten. Die [Entscheidungen](offene-fragen.yaml) dokumentieren die gewählten Varianten.

1. **Eingang** · Die vom Nutzer gestartete Steuerung ermittelt auch in einem Workspace mit mehreren Repos
   lokal das passende Ziel aus Auftrag und Kontext. Sie klärt Mehrdeutigkeiten
   und lässt Ziel und Standardbranch vor dem Start bestätigen
   ([ADR-0011](../adr/0011-zielauswahl.md)). Nur lokale Zuordnungen bestimmen das Profil vor jedem
   Modellzugriff der Factory. Der aufrufende Chat ist kein Reviewer. Bereits
   an einen Chat übermittelte Inhalte kann die CLI nicht zurückholen.
2. **Vergabe** · Alle Einstiege reservieren je Ziel atomar Branch und Arbeitsort.
   Die vereinbarte Basis wird auf eine vollständige Commit-ID aufgelöst.
   Gleichzeitige Starts, mehrere Klone und Wiederanläufe dürfen keinen fremden
   Lauf übernehmen. Bei unklarer Belegung bleibt der Arbeitsort gesperrt.
3. **Laufakte** · Außerhalb beider Git-Bäume liegen je Projekt und Lauf
   Planung, Fragen, Prompts, Rohantworten, Prüfberichte, Gate und Dossier.
   GitHub-Host und stabile Repo-ID verbinden die geschützten, versionierten
   Laufdateien mit dem Ziel. Nach einer Unterbrechung gleicht die Factory
   unter Betriebssystemsperre Journal und tatsächlichen Stand ab. Sie setzt
   eindeutige Läufe automatisch fort und fragt bei Unklarheiten nach
   ([ADR-0013](../adr/0013-wiederaufnahme.md)).
   Jede Revision bleibt getrennt. Nach Verlust gibt es keine Rekonstruktion
   aus GitHub. Ohne belegbare Zuordnung weder fortsetzen noch aufräumen.
4. **Rollen** · Planung und Testdesign erstellen fünf Ebenen. Drei unabhängige
   Planprüfungen sehen denselben Planstand. Erst danach setzt eine eigene
   Session die freigegebene Spezifikation um. Projektprüfungen laufen am
   festgelegten Commit. Drei neue Lesesessions prüfen den Code. Befunde mit
   Ursache im Plan gehen an die betroffene Ebene zurück. Änderungen entwerten
   abhängige Nachweise. Auch eine reine Dokumentationsänderung im Zielprojekt
   durchläuft beide Phasen.
5. **Veröffentlichung** · Nur der vertrauenswürdige lokale Ablauf darf schreiben.
   Planstand, Profil, Regelstand, Projekt, Lauf, Phase, Rolle, Basis und bei Code
   Head müssen zum Nachweis passen. Vor Push und PR-Schreiben erneut abgleichen.
   Bei Teilerfolg den tatsächlichen Remote-Zustand feststellen. Niemals einen
   fremden Branch überschreiben oder einen zweiten PR auf Verdacht erzeugen.
6. **Freigabe** · Nach grünem Gate bestätigt der Nutzer in beiden Profilen
   die Vorschau samt PR-Status vor dem ersten Push ([ADR-0014](../adr/0014-veroeffentlichung.md)). Die Zuständigkeit folgt
   [CODEOWNERS im Basisbranch](../adr/0015-codeowners.md). Im Profil `itdesign` bleibt der Release separat gesperrt,
   bis die menschliche Prüfung für den aktuellen Head belegt ist. Die Factory
   kann manuelle GitHub-Merges weder verhindern noch als Freigabe werten.
7. **Dienst** · Ab 0.2 starten und stoppen Nutzer den [Dienst](../adr/0010-hintergrunddienst.md)
   über die CLI oder die Skills in Codex und Claude. Er nutzt dieselbe
   Vergabe, Nachweisprüfung und Laufakte.
   Vor jeder Nacharbeit Status, Zuordnung und Vorschlagsgrundlage aktualisieren.
   Eine bestätigte Schließung mit oder ohne Merge beendet offene Vorschläge dieses PRs. Entscheidungen und
   Bereinigung müssen nach Unterbrechung wiederholbar sein.

## Risiken und überprüfbare Grenzen

| STRIDE | Gefährdung | Gefordertes Verhalten |
|---|---|---|
| S | Falsches Remote oder Konto | Unklare Identität sperrt Übermittlung und Schreibzugriff |
| T | Manipuliertes Ergebnis, Projektanweisung, geänderter Head | Zielcode darf Regeln und Nachweise nicht schreiben. Abweichung sperrt Veröffentlichung |
| R | Unklare Freigabe | Entscheidung samt Stand lokal nachvollziehbar halten, bei fehlender Evidenz sperren |
| I | Abfluss über Modell, Log, Git oder Sperrbildschirm | Kontext begrenzen, keine Zugangsdaten erfassen, ausgehende Felder erlaubnisbasiert bilden |
| D | Hängende Prüfung, Offlinebetrieb, voller Datenträger | Ohne vollständige Prüfung und gespeichertes Dossier keine Veröffentlichung, Speicherfehler direkt melden |
| E | Projektcode, Hooks oder Kommentare nutzen GitHub-Rechte | Prüfumgebung und Modellrollen ohne Veröffentlichungsrechte, keine Befehle aus Kommentaren |

Die technische Durchsetzung dieser Grenzen ist Voraussetzung für den Pilot.
LF-13 bis LF-17 betreffen Einstieg, Isolation, Laufakte, Veröffentlichung
und Freigabe. LF-18 betrifft den Dienst. Die [Aufgaben](5-tasks.md) ordnen
den Bestand den Bausteinen zu.

## Entscheidungen zu Start, Isolation und Veröffentlichung

```mermaid
flowchart LR
  start[LF-13 entschieden] --> detect[B · Aus Kontext ermitteln und bestätigen]
  isolation[LF-14 entschieden] --> sandbox[A · Lokale Sandbox mit Netz auf Nachfrage]
  duration[LF-24 entschieden] --> sameRun[B · Gleicher Aufruf und Prüfstand im selben Lauf]
  state[LF-15 entschieden] --> resume[B · Automatisch fortsetzen oder nachfragen]
  publish[LF-16 entschieden] --> confirm[A · Vor erstem Push bestätigen]
  approval[LF-17 entschieden] --> owners[C · CODEOWNERS im Zielrepo]
  owners --> coverage[LF-26 · Ein gültiges Review mit Marker pro PR]
  draft[LF-25 entschieden] --> choice[C · Draft oder Ready for review in der Vorschau]
  daemon[LF-18 entschieden] --> process[B · Manuell über CLI oder Chat]
```

Die Umsetzung muss vor dem Pilot belegen, dass
die lokalen Zuordnungen und Laufakten nur dem Nutzer zugänglich sind und
Projektprozesse weder diese Dateien noch Git-Zugangsdaten lesen können.
Auch Symlinks, Git-Konfiguration und Hooks des Ziels sind unvertrauenswürdig.
Vor der Übermittlung an Modelldienste braucht es eine explizite Freigabe
des zulässigen Kontexts je Profil. Bei unklarer Datenfreigabe anhalten.
Jede Rolle erhält einen bereinigten Kontext. Projektprüfungen starten
unter nativen App-Beschränkungen ohne Netzwerkzugriff. Ausnahmen benötigen vorherige
Zustimmung gemäß [ADR-0012](../adr/0012-lokale-sandbox.md). Die Freigabe gilt
nur im aktuellen Lauf bei identischem Prüfkommando, identischen Argumenten
und unverändertem Netzwerkziel, Zweck und Prüfstand. Ein grüner Test mit synthetischen Projekten
autorisiert keine Übertragung echter Projektdaten.

## Refinement nach den ersten Planreviews

```mermaid
flowchart LR
  veto[LF-19 entschieden] --> fix[A · Alle berechtigten Befunde beheben]
  time[LF-20 entschieden] --> unlimited[Keine Laufzeitgrenze · Abfrage alle 5 Minuten · Erinnerung nach 24 Stunden]
  data[LF-21 entschieden] --> policy[A · Automatisch nach Profil trennen]
  ci[LF-22 entschieden] --> rules[C · Bestehende Zielregeln ohne zusätzliche CI-Freigabe]
```

Die folgenden Anforderungen präzisieren die Abnahme.

- **Schnittstelle zu LF-13, LF-21 und LF-28** · Die technische Versionsabfrage
  läuft vor der fachlichen Anfrage und liefert nur die Schnittstellenversion.
  Sie enthält keine Projekt- oder Nutzerdaten und gelangt nicht in den Chat.
  Reine Abfragen starten keine [Wiederaufnahme](../adr/0013-wiederaufnahme.md).
  Die CLI versioniert Aufruf und Antwort gemeinsam. Beide Skills
  prüfen vor jedem Auftrag die angebotene Hauptversion. Bei fehlender oder
  inkompatibler Version ohne Seiteneffekt stoppen. Innerhalb einer Hauptversion
  nur optionale Felder ergänzen. Unbekannte Zustände erlauben keine Aktion.
  Fehler zeigen Schritt, sichere Ursache und Auftragsstatus im erlaubten Kontext.
- **LF-14, LF-21 und LF-30** · Die lokale Anzeige einer gefilterten Sicht
  braucht keine zusätzliche Zustimmung. Bei externer Übermittlung von
  Chat-Antworten einschließlich Werkzeugergebnissen vorab Empfänger und
  Inhalt rein lokal bestätigen lassen. Bei unklarem Transport keine
  Chat-Ausgabe, auch bei Statusabfragen. Der lokale Vermittler prüft Empfänger und Felder pro
  Projekt vor Ausgabe. Die Ausfallregel unten hat Vorrang vor allen
  profilabhängigen Ausgaben. Die vollständige Übersicht bleibt lokal.
  Bei Dateioperationen über die Factory gilt dieselbe Filterung.
  Dienststart und -stopp, Profilwahl, Konfliktauflösung, Netzwerkfreigabe, Veröffentlichung und
  Vorschlagszustimmung für `itdesign` erfordern eine belegte Nutzerentscheidung
  zum konkreten Gegenstand. Ein Skill kann die Anfrage vermitteln. Seine eigene
  Behauptung oder ein CLI-Parameter genügt nicht als Nachweis. Ohne Nachweis
  bleibt der Schritt gesperrt und die Entscheidung dem lokalen Nutzer vorbehalten.
- **LF-15** · Vergabe, Grenzverletzung, Gate, Zustimmung, Veröffentlichung und
  Bereinigung mit Laufreferenz, Typ, Zeitpunkt, Ergebnis und festem Grundcode
  protokollieren. Für jede sicher empfangene Start- oder Stoppanfrage
  des Dienstes vergibt der Vermittler eine eigene zufällige Vorgangsreferenz anstelle der
  Laufreferenz. Sie gilt nur für diesen Versuch, auch bei Ablehnung und
  unabhängig von der Anzahl betreuter PRs. Der Eintrag bleibt im geschützten
  lokalen Dienstjournal außerhalb der Projektläufe. Ohne gesicherten Eintrag
  unterbleibt die Steueraktion. Vor gesichertem Empfang
  keine Aktion, Referenz oder Ersatzprotokollierung. Bei unklarem Ausgang nach
  Übergabe gilt [ADR-0019](../adr/0019-vermittler.md). Keine Freitexte, Personen
  oder Zugangsdaten im Ereignisprotokoll.
- **LF-16 und LF-22** · Vom ersten Git-Aufruf bis zur Bereinigung kontrolliert
  die Factory Konfiguration und Ausführung. Keine projektspezifischen Hooks,
  Filter oder externen Helfer im privilegierten Kontext. Schreibrechte nur
  für den autorisierten Remote-Schritt. Bereits ein Push kann die Ziel-CI
  mit eigenen Rechten ausführen. Die Factory hält die bestehenden Zielregeln
  ein und verlangt gemäß [ADR-0004](../adr/0004-lokale-factory.md) keine
  zusätzliche CI-Freigabe, auch bei unbekannten oder geänderten Workflows.
- **Konkurrenz** · Nur die geprüfte Commit-ID übertragen. Branch serverseitig
  nur bei Abwesenheit anlegen, später nur vom erwarteten Remote-Head aus
  fortschreiben, ohne fremde Commits zu verwerfen. Push und PR bilden keine
  atomare Einheit. Ziel, Basis, Head, PR-Zuordnung und Zusammenfassung nach
  jedem Schreiben erneut lesen. Bei Konflikt möglichen Teilerfolg anzeigen,
  alle weiteren Schreibaktionen sperren und erneut prüfen. Keine automatische
  Rücknahme fremder Änderungen. Bei unklarer Antwort zuerst abgleichen.
- **LF-20** · [Keine Factory-Zeitlimits](../adr/0017-zeitverhalten.md).
  Auch Unterprozesse dürfen weiterlaufen. Bei externem Fehler oder manuellem
  Abbruch den Nachweis als unvollständig markieren, Fehlerdossier sichern und
  mögliche Teilerfolge prüfen. Die Reservierung bis zum belegten Ende halten.
  Ab 0.2 alle fünf Minuten prüfen, höchstens eine aktive Abfrage je PR.
  Letzten Erfolg und Störungen lokal anzeigen. Nach 24 Stunden an die
  ausstehende Freigabe im Profil itdesign für den jeweiligen Head erinnern.

### LF-19 · Plan, Code und Nacharbeit in beiden Profilen

Das Gate prüft gemäß [ADR-0016](../adr/0016-korrekturrunden.md) die einzelnen
Befunde und den bisherigen Verlauf. Ein Rollenurteil `pass` kann im bestehenden
Format Minor-Befunde enthalten. Auch diese erfordern Bearbeitung.

| Prüfstand | Nächster Schritt |
|---|---|
| Drei gültige Reviews, keine offenen Befunde | Übrige Freigaberegeln prüfen |
| Offener Minor, Major oder Blocker | Beheben oder begründet zur unabhängigen Nachprüfung vorlegen |
| Unklar, nicht lösbar oder nach drei Korrekturrunden noch offen | Anhalten und Nutzer im Einzelfall fragen |
| Fehlender, ungültiger oder widersprüchlicher Nachweis | Übergang bis zum gültigen Nachweis sperren |

## Nacharbeit und Betriebsgrenzen

- **LF-23** · Die [Nacharbeit](../adr/0009-review-kommentare.md) prüft
  unmittelbar vor und nach jedem Folgepush und jeder Aktualisierung der
  PR-Beschreibung, ob der PR offen und der Stand aktuell ist. Bei Schließung,
  Merge oder Unklarheit keine weiteren Änderungen. Mögliche Teilerfolge
  melden und den Arbeitsort bis zur Klärung behalten.
- **LF-17 und LF-26** · Eine nachgewiesene Zuständigkeit für mindestens einen
  geänderten Pfad genügt für das lokale Review mit Marker. Die übrigen
  GitHub-Anforderungen werden unabhängig davon ausgewiesen.
  Vor einer positiven Aussage müssen alle Seiten, Widerrufe,
  Berechtigungen und Head einen konsistenten Stand belegen. Bei Änderungen
  während der Abfrage vollständig neu bewerten. Fehlt der Nachweis, bleibt
  die Freigabe gesperrt. P10 führt zwei vollständige aufeinanderfolgende
  Lesedurchgänge aus. Jeweils zu Beginn und Ende Ziel, PR, Basis und Head
  vergleichen. Alle Seiten der geänderten Pfade und Reviews sowie die
  CODEOWNERS-Version im Basisbranch und die relevanten Berechtigungen
  einschließlich Teamzugehörigkeiten erneut lesen. Reviews mit stabiler ID,
  Autor, Reihenfolge, Commit, Zustand und Text vergleichen. Mindestens ein gültiger
  APPROVED-Eintrag muss selbst die erforderliche Markerzeile enthalten.
  Für die Abnahme sind mindestens zehn Unicode-Buchstaben oder Dezimalziffern
  nach dem Marker in derselben Zeile vorgesehen. Leerraum, Satzzeichen und
  sonstige Zeichen zählen nicht mit.
  Bei Abweichung beide Durchgänge verwerfen und neu bewerten. Bei Lücken,
  nicht nachweisbarer Vollständigkeit oder anhaltendem Widerspruch bleibt
  der Status offen. Zwei übereinstimmende Durchgänge belegen den beobachteten
  Stand zum Prüfzeitpunkt. Sie garantieren keine atomare Momentaufnahme und
  keine zukünftige Mergefähigkeit.
- **LF-20** · Vorschlag für die Dienstabnahme mit zehn offenen PRs
  und jeweils einer Sekunde Antwortzeit pro vollständiger PR-Prüfung.
  Höchstens zwei PRs gleichzeitig, zuerst die am längsten ungeprüften.
  Innerhalb eines Intervalls plus fünf Sekunden sind alle zehn aktualisiert.
  Wartezeiten des externen Dienstes haben Vorrang. Rückstand lokal ausweisen
  und in derselben Reihenfolge abarbeiten, ohne mehr Prozesse zu starten.
- **LF-21** · Die [Profiltrennung](../adr/0018-profiltrennung.md) greift vor
  jeder Ausgabe. Codex erhält Details zu `itdesign`, Claude zu `themattcode`. Vom
  jeweils anderen Profil bleibt nur die Anzahl offener Entscheidungen. Weder ein
  CLI-Schalter noch der lokale Prozessstart beweist eine menschliche Sitzung.
  Die Factory unterscheidet den bestätigten lokalen Nutzer und die
  eingerichteten App-Zugänge bei jedem Zugriff. Ist allein die Empfängerzuordnung
  unklar, darf der verifizierte Vermittler nur die aktuelle Gesamtzahl liefern.
- **Ausfallregel** · Fehlt der Nachweis der Vermittleridentität, fällt der
  Vermittler aus oder fehlt eine verlässliche aktuelle Anzahl, erscheint für
  alle Empfänger nur eine neutrale lokale Störungsmeldung. Keine geschützte
  Ausgabe, kein Chatinhalt, keine Zahl aus Cache, Schätzung oder Ersatzwert.

## Abnahmekriterien für die lokalen Zugriffsgrenzen

- **P0** · Der Vermittler ist eine interne Funktion der lokalen Steuerung.
  Die Factory prüft Zuordnung von App oder lokalem Nutzer, Sitzung, Empfänger,
  Profil, Ziel, Auftrag, Rolle, Wirkung und Sperre vor jeder Aktion.
  Die strengste Regel aus ADR-0021 hat Vorrang. Unzulässige Aktionen sperren,
  unklare stoppen und kritische erst nach konkreter Zustimmung ausführen.
  Profile bleiben auch bei Chat-Start strikt getrennt. Ungeprüfte Anfragen oder Antworten
  erlauben keinen Zugriff. Die Versionsabfrage öffnet keine Daten.
  Die von der Steuerung verwalteten Zuordnungen bleiben von den getrennten
  Profilablagen unabhängig. P2 verwendet die Prüfung für Zuordnungen,
  P3 für die Wiederaufnahme. Die Regeln in ADR-0019 gelten auch bei
  Verwendung derselben Repo-ID und Laufreferenz in beiden Profilen.
- **P5 und P11** · Projektprozesse, Modellrollen und Skills erhalten nur
  freigegebene Inhalte. Die Factory darf auch über Werkzeuge
  keine fremden Profildaten, internen Akten oder Geheimnisse weitergeben.
  Kein privilegierter Aufruf aus Projektcode. Die Überprüfung eines Skills
  erfordert keine unabhängige Analyse sämtlicher nativer App-Rechte.
  Für menschliche Aktionen eine authentische Interaktion zum konkreten
  Vorgang prüfen oder lokal beim Nutzer einholen.
  Ein früherer Dienststart autorisiert keinen weiteren Start oder Stopp.
- **P5** · Auch ein genehmigter Empfänger darf nur die für den Zweck
  freigegebenen Daten erhalten. Beim Abruf von Abhängigkeiten ausschließlich
  die benötigten Ressourcen und Methoden erlauben. Keine frei wählbaren
  Nutzdaten, Header oder URL-Parameter aus dem Projektprozess durchreichen.
  Ohne durchsetzbare Begrenzung bleibt das Netz gesperrt.
- **Alle Entscheidungsdialoge** · Auch bei LF-30, Ziel- und Profilwahl, Netzwerkzugriff,
  Dienststeuerung, Konflikten, Veröffentlichung und Nacharbeit alle fremden
  Texte, Pfade, Argumente und Diffs in Terminal und Chat als Daten darstellen. Steuerzeichen und Richtungswechsel
  sichtbar kodieren, aktive Formatierung unterbinden und vertrauenswürdige
  Entscheidungsfelder getrennt anzeigen. Die Zustimmung gilt für die
  vollständigen Originalwerte. Bei unvollständiger Darstellung anhalten.

## W1 · Profilwahl im Template, Version 2

Die Profilwahl wechselt von allgemeinen Bezeichnungen zu eindeutigen Namen
für die beiden Nutzungskontexte. Damit gilt pro Kontext genau ein Name.
Vor dem ersten Lauf mit Version 2 in `active_profile`, `FACTORY_PROFILE`
und `--profile` den Wert `privat` durch `themattcode` und `firma` durch
`itdesign` ersetzen. Eigene Profildefinitionen unter `profiles` entsprechend
umbenennen. Alte Namen erhalten keine Aliase. Eine unbekannte Auswahl stoppt
den Lauf vor dem Modellzugriff, damit sie nicht zum falschen Dienst führt.

Die Version der Profilwahl betrifft die zulässigen Namen. Das YAML-Format
von `factory/profiles.yaml` bleibt bei `version: 1`, da sich Struktur und
Datentypen nicht ändern. Die Zuordnung von Zielrepos im lokalen Pilot bleibt
von dieser Migration unberührt.
