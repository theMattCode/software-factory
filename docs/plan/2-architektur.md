---
ebene: 2
status: entwurf
---
```mermaid
flowchart LR
  subgraph local [Lokaler Rechner]
    skills[Terminal und beide Skills] --> cli[Factory-CLI]
    service[PR-Dienst ab 0.2] --> core[Ablaufsteuerung]
    cli --> core
    core --> store[(Lokale Laufakten und Zuordnungen)]
    core --> gate[Prüfung und Dossier]
    gate -->|Geprüfter Stand| publisher[GitHub-Zugriff]
    core --> roles[Getrennte Rollen]
    service -->|Nur Anzahl| os[Systemhinweis]
    subgraph isolated [Unvertrauenswürdige Projektinhalte]
      checkout[Zielcheckout oder Worktree] --> checks[Projektprüfungen]
    end
    roles -->|Nur Umsetzung schreibt| checkout
    checks -->|Ergebnis| gate
    roles -->|Reviews| gate
  end
  roles <-->|Freigegebener Kontext| model[[Modelldienst]]
  publisher <-->|Git und PR-Daten| github[[Ziel-GitHub]]
  github -->|Externe Daten| service
```

# Grenzen und Datenfluss

Die [ADRs 0004 bis 0010](../adr/0004-lokale-factory.md) bestimmen das Verhalten.
Die folgenden Bausteine beschreiben Verantwortlichkeiten. Konkrete Verträge
und Schutzmechanismen stehen zum [Refinement](offene-fragen.yaml).

1. **Eingang** · Die CLI identifiziert Ziel, Basis und Auftrag. Die Skills
   delegieren an sie. Nur lokale Zuordnungen bestimmen das Profil vor jedem
   Modellzugriff der Factory. Der aufrufende Chat ist kein Reviewer. Bereits
   an einen Chat übermittelte Inhalte kann die CLI nicht zurückholen.
2. **Vergabe** · Alle Einstiege reservieren je Ziel atomar Branch und Arbeitsort.
   Die vereinbarte Basis wird auf eine vollständige Commit-ID aufgelöst.
   Gleichzeitige Starts, mehrere Klone und Wiederanläufe dürfen keinen fremden
   Lauf übernehmen. Bei unklarer Belegung bleibt der Arbeitsort gesperrt.
3. **Laufakte** · Außerhalb beider Git-Bäume liegen je Projekt und Lauf
   Planung, Fragen, Prompts, Rohantworten, Prüfberichte, Gate und Dossier.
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
6. **Freigabe** · Ein grünes lokales Prüfergebnis erlaubt die vereinbarte
   Veröffentlichung. Im Firmenprofil bleibt der Release separat gesperrt,
   bis die menschliche Prüfung für den aktuellen Head belegt ist. Die Factory
   kann manuelle GitHub-Merges weder verhindern noch als Freigabe werten.
7. **Dienst** · Ab 0.2 nutzt er dieselbe Vergabe, Nachweisprüfung und Laufakte.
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
  start[LF-13 Start] --> explicit[A · Checkout und Basis angeben]
  start --> detect[B · Ermitteln und bestätigen]
  isolation[LF-14 Isolation] --> sandbox[A · Offline-Sandbox]
  isolation --> vm[B · VM je Lauf]
  state[LF-15 Abbruch] --> manual[A · Manuell klären]
  state --> resume[B · Geprüfter Wiederanlauf]
  publish[LF-16 Veröffentlichung] --> confirm[A · Vor Push bestätigen]
  publish --> upfront[B · Bei Start autorisieren]
  approval[LF-17 Freigabe] --> list[A · Lokale Liste]
  approval --> team[B · GitHub-Team]
  daemon[LF-18 Dienst] --> login[A · Bei Anmeldung]
  daemon --> process[B · Explizit starten]
```

Unabhängig von der Variante muss die Umsetzung vor dem Pilot belegen, dass
die lokalen Zuordnungen und Laufakten nur dem Nutzer zugänglich sind und
Projektprozesse weder diese Dateien noch Git-Zugangsdaten lesen können.
Auch Symlinks, Git-Konfiguration und Hooks des Ziels sind unvertrauenswürdig.
Vor der Übermittlung an Modelldienste braucht es eine explizite Freigabe
des zulässigen Kontexts je Profil. Bei unklarer Datenfreigabe anhalten.
Die genaue Auswahl der Dateien, Prüfkommandos und erlaubten Empfänger gehört
zur Ausarbeitung von LF-14. Ein grüner Test mit synthetischen Projekten
autorisiert keine Übertragung echter Projektdaten.
