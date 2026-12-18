# ADR-0019 · Native App-Berechtigungen und profilgebundener Zugriff

> [Current release](0023-skills-only.md) · The app controls access. Future helpers must verify native evidence independently and use the same nonblocking OS lock for every access to a recipient journal, including within one process.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  codex[Codex App] --> native[App-Zugang und Auftrag zuordnen]
  claude[Claude Code] --> native
  native -->|Unzureichend oder unklar| stop[Neutral anhalten]
  native -->|Passend| guard[Interne Zugriffsprüfung der Factory]
  local[Authentischer lokaler Nutzer] --> guard
  guard -->|Auftrag und Profil stimmen| select{Geprüftes Profil}
  select -->|itdesign| work[(Eigene Akten und Journal für itdesign)]
  select -->|themattcode| privateStore[(Eigene Akten und Journal für themattcode)]
  guard -->|Konflikt oder fehlender Nachweis| stop
```

[LF-27 D](../plan/offene-fragen.yaml) ersetzt die frühere Pflicht zu
einem eigenen Vermittlerprozess mit lokaler Prozesskommunikation. Der
Vermittler bezeichnet jetzt die interne Zugriffsprüfung der Factory. Die
Factory betreibt weder eine eigene Sandbox noch eine VM und benötigt keinen
zusätzlichen Systemnutzer. Der ab 0.2 manuell gestartete PR-Dienst bleibt
eine eigene Komponente.

## Sicherheitsgrenze seit LF-29 A

[ADR-0021](0021-aktionsfreigaben.md) ersetzt die ursprüngliche Vorgabe einer
vom Betriebssystem unabhängig belegten App-Isolation. Die Factory vertraut
Codex und Claude samt ihren nativen Freigaben. Sie kontrolliert die eigenen
Aufträge, Datenflüsse und Werkzeugaufrufe. Das verbleibende Risiko direkter
App-Zugriffe außerhalb des Factory-Ablaufs ist akzeptiert. Diese Ausnahme
erstreckt sich nicht auf unvertrauenswürdigen Projektcode oder fremde Inhalte.

## Vertrauenswürdiger Einstieg

Sowohl das Terminal als auch ein bereits geöffneter passender Chat dürfen
über die lokale Steuerung starten. Der Start der App durch die Factory
ist keine Voraussetzung. Die installierte Integration liefert den
App- und Sitzungskontext getrennt von den Auftragsdaten. Jede Integration
ist fest auf genau ihren Empfänger begrenzt. Die Factory vergleicht ihn
vor jedem Zugriff mit der lokalen Zielzuordnung und dem Auftrag. Codex darf
nur mit `itdesign` arbeiten, Claude nur mit `themattcode`. Lokale Vollansicht
nur für den bestätigten interaktiven Nutzer. Dienst und Ablaufsteuerung
brauchen ebenfalls eine eindeutige Profilbindung je Zugriff.

Ein freies CLI-Argument, eine Umgebungsvariable, ein Projektpfad oder
eine Modellantwort beweist weder App-Zuordnung noch Nutzerzustimmung.
Ohne passenden Zugang gibt es keine geschützte Aktion. Die technische
Versionsabfrage bleibt davon unabhängig. Die Steuerung prüft die Aktion
nach LF-30 und bindet Freigaben an die aktuelle Sitzung. Änderungen an
Konfiguration, Zielzuordnung oder Rechten erfordern eine erneute Prüfung.
Fehlende, veraltete oder widersprüchliche Nachweise sperren den Schritt.

Nur die Steuerung öffnet interne Dateien für den Auftrag. Sie vererbt
weder offene Akten noch Zugangsdaten an Projektprozesse. Modellrollen
erhalten freigegebene Ausschnitte. Antworten sind Daten. Verweigert die
App eine Aktion, darf die Factory sie nicht auf einem anderen Weg ausführen.
Bei unsicherem Prozessende bleibt die Reservierung nach ADR-0017 bestehen.

## Getrennte Daten und Lebensdauer

Nur die vertrauenswürdige lokale Steuerung darf die gemeinsamen
Zuordnungsregeln oder profilübergreifende Zähler lesen. Sie wertet die Regeln
vor der Profilauswahl ohne Modellzugriff aus. Unvertrauenswürdige Prozesse
erhalten weder die Regeldateien noch direkten Zugriff auf die internen
Ablagen. Eine Berechtigung für ein Profil öffnet keine andere Ablage.
Getrennte Wurzeln für Akten, Journale, Sperren, temporäre Daten und Caches
liegen außerhalb der Repositories. Worktrees und freigegebene Projektdaten
gehören jeweils zu einem Profil. Auch alternative Pfade, Links, gemeinsam
genutzte Werkzeuge und Logausgaben dürfen diese Trennung nicht umgehen.
Keine automatische Übernahme alter, nicht profilgebundener Daten.

Die Factory öffnet pro autorisiertem Zugriff nur die passende Ablage.
Jede Akte und jedes Laufereignis trägt das Profil in der
[Speicherhülle](0020-json.md). Ein
vertauschter Datensatz scheitert auch bei identischem Projekt und Lauf.

## Gleichzeitige Aufträge

CLI und PR-Dienst nutzen dieselben nicht blockierenden Betriebssystemsperren.
Dauerhafte Sperrdateien werden weder umbenannt noch gelöscht.

- Eine kurze Profilsperre schützt den jeweiligen Ablageindex. Die zentrale
  Regelliste hat eine eigene kurze Sperre.
- Die Vergabe erfolgt unter einer kurzen Projektsperre für GitHub-Host
  und stabile Repo-ID über alle Klone. Eindeutige Reservierungen im
  Projektindex sichern Branch und Arbeitsort auch nach Sperrfreigabe.
- Bei belegter Kurzsperre alle Kurzsperren freigeben, den Stand nach
  erneutem Erwerb neu lesen und die Voraussetzungen erneut prüfen.
  Keine Teilreservierung verwenden. Bei unklarer Sperre anhalten.
- Die Laufzeitsperre gilt nur für Profil, Projekt und Lauf. Konkurrierende
  Prozesse dürfen denselben Lauf nicht übernehmen. Im Prozess teilen nur
  Zugriffe auf denselben Lauf Sperre und Journal. Verschiedene Läufe
  desselben Profils bleiben unabhängig. Nach dem letzten Zugriff und
  Vorgang schließt das jeweilige Journal vor Sperrfreigabe.

Vor Änderungen Journal und Sollstand prüfen. Es gibt keinen direkten Ersatzweg
zu den Dateien. Für Ausgaben gilt [ADR-0018](0018-profiltrennung.md).

## Protokollierung der Dienststeuerung

Ab 0.2 verwenden alle lokalen Steuerungen eine eigene dienstweite
Steuerungssperre unabhängig von Profil, Projekt und Lauf. Sie serialisiert
den gesicherten Empfang, den Abgleich von Dienstzustand und Dienstjournal,
die Entscheidung, die Steueraktion und die Protokollierung ihres Ergebnisses.
Sie gilt auch ohne betreute PRs. Vor jeder neuen Aktion nach Unterbrechung
den realen Prozesszustand und die letzte protokollierte Wirkung prüfen.
Bei Unklarheit keine weitere Aktion. Nur der Dienst selbst hält von
seinem Start vor der ersten Verarbeitung bis zum Ende eine gesonderte
exklusive Instanzsperre. Der Dienst benötigt die Steuerungssperre weder
zum Start noch zum Beenden. Nur die Steuerung schreibt das Dienstjournal.
Kein automatischer Neustart.

Erst mit dem gesicherten Empfang eines Start- oder Stoppauftrags bei der geprüften
lokalen Steuerung beginnt die Protokollpflicht. Der Vermittler vergibt eine eigene
Vorgangsreferenz und protokolliert auch Ablehnungen. Ohne gesicherten Empfang
gibt es keine Aktion, keine Referenz, keinen Eintrag und kein Ersatzprotokoll
beim Client. Nur der Vermittler darf das Dienstjournal schreiben.

Scheitert das Sichern des Vorgangs, unterbleibt die Steueraktion. Bei
Verbindungsverlust nach der Übergabe ist der Ausgang möglicherweise unklar.
Vor einem weiteren Versuch den tatsächlichen Dienstzustand mit dem Journal
abgleichen. Keine automatische Wiederholung eines Steuerbefehls.

## Ausfall

Bei unklarer Sperre, verletzter Profiltrennung, nicht belegter Identität
oder Ausfall gibt es keinen direkten Ersatzweg zu den Dateien und keine
geschützte Aktion. Ohne Vermittler ist auch keine verlässliche Anzahl
verfügbar. Bei fehlender Authentizität der Zugriffsprüfung, Ausfall oder nicht verlässlich
ermittelbarer Anzahl erscheint für alle Empfänger ausschließlich eine neutrale
lokale Störungsmeldung. Weder Details noch geschätzte oder gespeicherte Zahlen
gelangen in Chats oder Systemhinweise. Eine unbekannte Empfängerzuordnung
bei funktionierender Vermittlung richtet sich dagegen nach ADR-0018.
Die Steuerung prüft das Journal vor geschützten Änderungen.
Nur die in [ADR-0013](0013-wiederaufnahme.md) beschriebenen Starts dürfen
unterbrochene Aufträge fortsetzen. Bereits ausgelöste externe Aktionen werden
vor Wiederholung abgeglichen.
