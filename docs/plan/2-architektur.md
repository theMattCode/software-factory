---
ebene: 2
status: entwurf
---
```mermaid
flowchart LR
  subgraph local [Lokaler Rechner]
    skills[Terminal und beide Skills] --> cli[Factory-CLI]
    cli -->|Manueller Start und Stopp| service[PR-Dienst ab 0.2]
    service --> core[Ablaufsteuerung]
    cli --> core
    core --> store[(Lokale Laufakten und Zuordnungen)]
    core --> gate[Prüfung und Dossier]
    gate -->|Erste Veröffentlichung| preview[Vorschau und Nutzerbestätigung]
    preview -->|Bestätigter Stand| publisher[GitHub-Zugriff]
    gate -->|Geprüfte Nacharbeit nach LF-10| publisher
    core --> roles[Getrennte Rollen]
    service -->|Nur Anzahl| os[Systemhinweis]
    subgraph isolated [Unvertrauenswürdige Projektinhalte]
      checkout[Zielcheckout oder Worktree] --> checks[Projektprüfungen in lokaler Sandbox]
    end
    roles -->|Nur Umsetzung schreibt| checkout
    checks -->|Netzbedarf| core
    core -->|Netz nur nach Zustimmung| checks
    checks -->|Ergebnis| gate
    roles -->|Reviews| gate
  end
  roles <-->|Freigegebener Kontext| model[[Modelldienst]]
  publisher <-->|Git und PR-Daten| github[[Ziel-GitHub]]
  github -->|Externe Daten| service
```

# Grenzen und Datenfluss

Die [ADRs 0004 bis 0015](../adr/0004-lokale-factory.md) bestimmen das Verhalten.
Die folgenden Bausteine beschreiben Verantwortlichkeiten. Konkrete Verträge
und Schutzmechanismen stehen zum [Refinement](offene-fragen.yaml).

1. **Eingang** · Die CLI ermittelt auch in einem Workspace mit mehreren Repos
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
   [CODEOWNERS im Basisbranch](../adr/0015-codeowners.md). Im Firmenprofil bleibt der Release separat gesperrt,
   bis die menschliche Prüfung für den aktuellen Head belegt ist. Die Factory
   kann manuelle GitHub-Merges weder verhindern noch als Freigabe werten.
7. **Dienst** · Ab 0.2 starten und stoppen Nutzer den [Dienst](../adr/0010-hintergrunddienst.md)
   über die CLI oder die Skills in Codex und Claude. Er nutzt dieselbe
   Vergabe, Nachweisprüfung und Laufakte.
   Vor jeder Nacharbeit Status, Zuordnung und Vorschlagsgrundlage aktualisieren.
   Ein zwischenzeitlicher Merge beendet offene Vorschläge. Entscheidungen und
   Bereinigung müssen nach Unterbrechung wiederholbar sein.

## Risiken und überprüfbare Grenzen

| STRIDE | Gefährdung | Gefordertes Verhalten |
|---|---|---|
| S | Falsches Remote oder Konto | Unklare Identität sperrt Übermittlung und Schreibzugriff |
| T | Manipuliertes Ergebnis, Projektanweisung, geänderter Head | Zielcode darf Regeln und Nachweise nicht schreiben. Abweichung sperrt Veröffentlichung |
| R | Unklare Freigabe | Entscheidung samt Stand lokal nachvollziehbar halten, bei fehlender Evidenz sperren |
| I | Abfluss über Modell, Log, Git oder Sperrbildschirm | Kontext begrenzen, keine Zugangsdaten erfassen, ausgehende Felder erlaubnisbasiert bilden |
| D | Hängende Prüfung, Offlinebetrieb, voller Datenträger | Ohne vollständige Prüfung und gespeichertes Dossier stoppen, Speicherfehler direkt melden |
| E | Projektcode, Hooks oder Kommentare nutzen GitHub-Rechte | Prüfumgebung und Modellrollen ohne Veröffentlichungsrechte, keine Befehle aus Kommentaren |

Die technische Durchsetzung dieser Grenzen ist Voraussetzung für den Pilot.
LF-13 bis LF-17 betreffen Einstieg, Isolation, Laufakte, Veröffentlichung
und Freigabe. LF-18 betrifft den Dienst. Die [Aufgaben](5-tasks.md) ordnen
den Bestand den Bausteinen zu.

## Varianten für die erste Runde

```mermaid
flowchart LR
  start[LF-13 entschieden] --> detect[B · Aus Kontext ermitteln und bestätigen]
  isolation[LF-14 entschieden] --> sandbox[A · Lokale Sandbox mit Netz auf Nachfrage]
  duration[LF-24 entschieden] --> sameRun[B · Gleicher Aufruf und Prüfstand im selben Lauf]
  state[LF-15 entschieden] --> resume[B · Automatisch fortsetzen oder nachfragen]
  publish[LF-16 entschieden] --> confirm[A · Vor erstem Push bestätigen]
  approval[LF-17 entschieden] --> owners[C · CODEOWNERS im Zielrepo]
  draft[LF-25 entschieden] --> choice[C · Draft oder Ready for review in der Vorschau]
  daemon[LF-18 entschieden] --> process[B · Manuell über CLI oder Chat]
```

Unabhängig von der Variante muss die Umsetzung vor dem Pilot belegen, dass
die lokalen Zuordnungen und Laufakten nur dem Nutzer zugänglich sind und
Projektprozesse weder diese Dateien noch Git-Zugangsdaten lesen können.
Auch Symlinks, Git-Konfiguration und Hooks des Ziels sind unvertrauenswürdig.
Vor der Übermittlung an Modelldienste braucht es eine explizite Freigabe
des zulässigen Kontexts je Profil. Bei unklarer Datenfreigabe anhalten.
Jede Rolle erhält einen bereinigten Kontext. Projektprüfungen starten
in einer lokalen Sandbox ohne Netzwerkzugriff. Ausnahmen benötigen vorherige
Zustimmung gemäß [ADR-0012](../adr/0012-lokale-sandbox.md). Die Freigabe gilt
nur im aktuellen Lauf bei identischem Prüfkommando, identischen Argumenten
und unverändertem Netzwerkziel, Zweck und Prüfstand. Ein grüner Test mit synthetischen Projekten
autorisiert keine Übertragung echter Projektdaten.

## Refinement nach den ersten Planreviews

```mermaid
flowchart LR
  veto[LF-19 Veto] --> blocker[A · Blocker]
  veto --> field[B · Zusätzliches Feld]
  time[LF-20 Fristen] --> fixed[A · Einheitlich]
  time --> perproject[B · Pro Projekt]
  data[LF-21 Skill-Ausgabe] --> policy[A · Profilregel]
  data --> once[B · Einzelfreigabe]
  ci[LF-22 Ziel-CI] --> owner[A · Projektbestätigung]
  ci --> pilot[B · Beschränkter Pilot]
```

Die folgenden Anforderungen sind Vorschläge zur Abnahme der offenen Verträge.

- **Schnittstellenvorschlag zu LF-13 und LF-21** · Die CLI versioniert Aufruf und Antwort gemeinsam. Beide Skills
  prüfen vor jedem Auftrag die angebotene Hauptversion. Bei fehlender oder
  inkompatibler Version ohne Seiteneffekt stoppen. Innerhalb einer Hauptversion
  nur optionale Felder ergänzen. Unbekannte Zustände erlauben keine Aktion.
  Fehler zeigen Schritt, sichere Ursache und Auftragsstatus im erlaubten Kontext.
- **LF-14 und LF-21** · Rückgaben an Chats sind eigene Datenübermittlungen,
  auch bei Statusabfragen. Der lokale Vermittler prüft Empfänger und Felder pro
  Projekt vor Ausgabe. Ohne belastbare Berechtigung nur eine Gesamtzahl, keine
  identifizierenden Fehlertexte. Die vollständige Übersicht bleibt lokal.
  Ein Skill darf diese Sperre auch über direkte Dateizugriffe nicht umgehen.
- **LF-15** · Vergabe, Grenzverletzung, Gate, Zustimmung, Veröffentlichung und
  Bereinigung mit Laufreferenz, Typ, Zeitpunkt, Ergebnis und festem Grundcode
  protokollieren. Keine Freitexte, Personen oder Zugangsdaten im Ereignisprotokoll.
- **LF-16 und LF-22** · Vom ersten Git-Aufruf bis zur Bereinigung kontrolliert
  die Factory Konfiguration und Ausführung. Keine projektspezifischen Hooks,
  Filter oder externen Helfer im privilegierten Kontext. Schreibrechte nur
  für den autorisierten Remote-Schritt. Bereits ein Push kann die Ziel-CI
  mit eigenen Rechten ausführen. Unbekannte, geänderte oder ungeeignete
  Ausführungspfade sperren die Veröffentlichung bis zur Prüfung.
- **Konkurrenz** · Nur die geprüfte Commit-ID übertragen. Branch serverseitig
  nur bei Abwesenheit anlegen, später nur vom erwarteten Remote-Head aus
  fortschreiben, ohne fremde Commits zu verwerfen. Push und PR bilden keine
  atomare Einheit. Ziel, Basis, Head, PR-Zuordnung und Zusammenfassung nach
  jedem Schreiben erneut lesen. Bei Konflikt möglichen Teilerfolg anzeigen,
  alle weiteren Schreibaktionen sperren und erneut prüfen. Keine automatische
  Rücknahme fremder Änderungen. Bei unklarer Antwort zuerst abgleichen.
- **LF-20** · Bei Ablauf der jeweiligen Grenze den Aufruf abbrechen, lokale
  Unterprozesse beenden, Nachweis als unvollständig markieren und Fehlerdossier
  sichern. Bis zum belegten Ende bleibt die Reservierung gesperrt. Externe
  Teilerfolge abgleichen. Menschliche Entscheidungen verfallen dadurch nicht.
  Ab 0.2 je PR höchstens eine aktive Abfrage, nächster Versuch frühestens im
  Folgeintervall und unter Beachtung vorgegebener Wartezeiten. Letzten Erfolg
  und Störung lokal anzeigen. Bei erreichbarem Dienst einmal je Intervall prüfen.
  Eskalation ab erstmaligem Warten auf Freigabe des jeweiligen Head messen.

### LF-19 · Entscheidungstabelle für beide Phasen einschließlich Nacharbeit

Das Rollenurteil `fail` fasst Major und Blocker zusammen. Die vorgeschlagene
Gate-Regel wertet die konkreten Befunde aus. Inkonsistente Urteile sperren.

| Gültiges Ergebnis aller Rollen | Privat | Firma |
|---|---|---|
| Nur Minor oder keine Befunde | weiter | weiter |
| Major ohne Blocker und ohne zusätzliches Veto | Warnung, weiter | Stopp |
| Blocker einer Rolle | Stopp | Stopp |
| Zusätzliches Veto einer Rolle, nur Option B | Stopp | Stopp |

Bei A ist ausschließlich ein Blocker das Veto. Bei B erfordert der versionierte
Ergebnisvertrag eine ausdrückliche Angabe je Rolle. Ein fehlender oder ungültiger
Nachweis sperrt unabhängig von dieser Tabelle. Alle übrigen Gates gelten weiter.

## Grenzen vor der Entscheidung

```mermaid
flowchart LR
  race[LF-23 · PR-Status und Branch getrennt] --> check[A · Beidseitig prüfen und Teilerfolg melden]
  race --> stop[B · Bei fehlender Garantie vor Push anhalten]
```

- **LF-16 und LF-23** · Auch bei unverändertem Head kann ein PR während der
  Nacharbeit schließen. Bei A vor jedem Schreiben und unmittelbar danach
  zusätzlich den offenen Status prüfen. Ein schon erfolgter Push kann die CI
  ausgelöst haben. Bei Schließung den Teilerfolg melden, weitere Änderungen
  sperren und den Arbeitsort bis zur Klärung behalten. B würde bei fehlender
  Garantie die automatische Veröffentlichung aus ADR-0009 einschränken.
- **LF-17** · Vor einer positiven Aussage müssen alle Seiten, Widerrufe,
  Berechtigungen und Head einen konsistenten Stand belegen. Bei Änderungen
  während der Abfrage vollständig neu bewerten. Fehlt der Nachweis, bleibt
  die Freigabe gesperrt. Die technische Nachweismethode gehört zum Vertrag.
- **LF-20** · Für beide Varianten ist eine Auffanggrenze auch für lokale
  Unterprozesse nötig. Vorschlag für die Dienstabnahme mit zehn offenen PRs
  und jeweils einer Sekunde Antwortzeit pro vollständiger PR-Prüfung.
  Höchstens zwei PRs gleichzeitig, zuerst die am längsten ungeprüften.
  Innerhalb eines Intervalls plus fünf Sekunden sind alle zehn aktualisiert.
  Wartezeiten des externen Dienstes haben Vorrang. Rückstand lokal ausweisen
  und in derselben Reihenfolge abarbeiten, ohne mehr Prozesse zu starten.
- **LF-21** · ADR-0010 beschreibt eine gemeinsame vollständige Übersicht.
  Eine nach Empfänger eingeschränkte Ausgabe ist ein Änderungsvorschlag.
  Nach der Entscheidung ADR und Abnahme gemeinsam fortschreiben. Weder ein
  CLI-Schalter noch der lokale Prozessstart beweist eine menschliche Sitzung.
  Der Vermittler muss den Benutzer technisch von aufrufenden Skills trennen,
  auch bei direktem CLI- oder Dateizugriff. Ohne Nachweis ausschließlich die
  Gesamtzahl, selbst bei Fehlern. Vor Klärung keine Detailfreigabe an Skills.
