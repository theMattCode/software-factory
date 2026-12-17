# ADR-0019 · Native App-Berechtigungen und profilgebundener Zugriff

```mermaid
flowchart TD
  codex[Codex App] --> native[Effektive native Rechte prüfen]
  claude[Claude Code] --> native
  native -->|Unzureichend oder unklar| stop[Neutral anhalten]
  native -->|Nachgewiesen| guard[Interne Zugriffsprüfung der Factory]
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

## Sicherheitsgrenze

Die native Umgebung muss die erforderlichen Beschränkungen tatsächlich
erzwingen. Die interne Prüfung entscheidet vor jeder Aktion anhand aktueller,
unabhängig belegter Rechte. Sie bindet Client und Sitzung an den konkreten
Auftrag, die Aktion, das Projekt, den Lauf und das aus den Regeln ermittelte
Profil. Codex darf ausschließlich mit `itdesign` arbeiten, Claude ausschließlich
mit `themattcode`. Ein unpassender Client stoppt vor jedem Datenzugriff.
Die lokale Vollansicht setzt einen unabhängig bestätigten interaktiven Nutzer
voraus. Sie liest jede zulässige Sicht getrennt. Dienst und Ablaufsteuerung
brauchen ebenfalls einen Beleg für genau ein Profil pro Zugriff.

Argumente, Umgebungsvariablen, Arbeitsverzeichnis, Prozessname, TTY und
Selbstauskünfte eines Skills sind keine Belege. Eine native Freigabe für
eine einzelne Aktion ersetzt keine Auftragsprüfung. Die Freigabe erlischt
bei geänderter Sitzung, Konfiguration, Zielzuordnung oder Rechteausweitung.
Fehlende, veraltete oder widersprüchliche Nachweise sperren den Zugriff.
Die reine Versionsabfrage bleibt davon unabhängig.

Die Prüfung umfasst direkte Lese- und Schreibwege, Kindprozesse, alternative
Werkzeuge und Netzwerk. Unbeschränkte Ausführung, Umgehung durch erneute
Ausführung außerhalb des Schutzes und ungeprüfte Werkzeuge schließen einen
geschützten Lauf aus. Eine gesperrte Shell alleine genügt nicht. Das gilt auch
für [Codex](https://developers.openai.com/codex/agent-approvals-security/)
und [Claude Code](https://code.claude.com/docs/en/sandboxing).
Vor realer Nutzung für jeden Client die effektiven Grenzen mit T-01 und
T-08 belegen. Ohne geeigneten Nachweis bleibt der Einstieg gesperrt.

## Vertrauenswürdiger Einstieg

Der lokale Nutzer startet die Steuerung aus einer vertrauenswürdigen
Installation außerhalb des Projekt- und App-Kontexts. Sie ist der Elternprozess
der von ihr gestarteten, nativ beschränkten Arbeitsschritte. Nur die Steuerung
öffnet die internen Dateien. Sie vererbt keine offenen Akten, Berechtigungen
oder Zugangsdaten an Kindprozesse. Eine im Chat aufgerufene Kopie der CLI
hat ausschließlich die Rechte der aufrufenden App. Es gibt keinen
privilegierten Rückkanal und keinen Rechtewechsel durch CLI-Argumente.

Für Codex und Claude gilt je Sitzung: Die Steuerung muss vor Datenübergabe
den tatsächlich gestarteten Client, die von der Plattform erzwungenen
Berechtigungen und das verfügbare Werkzeugset unabhängig von dessen Angaben
prüfen. Grundlage sind der von ihr überwachte Prozess und die effektive
native Richtlinie einschließlich vererbter Rechte und Ausnahmen. Der
Verifikator gleicht vor jedem geschützten Schritt den laufenden Prozess und
dessen nachweislich unveränderte Grenzen mit der geprüften Sitzung ab.
Die Steuerung übergibt nur den auf diesen Auftrag reduzierten Kontext und
liest Antworten als nicht vertrauenswürdige Eingaben über die gebundenen Standardkanäle.
Eine Antwort ist keine Autorisierung. Der Zugriff auf den Zielcheckout
beschränkt sich auf das genehmigte Profil und die Rolle.

Für unabhängig geöffnete App-Sitzungen fehlt ohne nachweisbare Zuordnung
dieser Vertrauenspfad. Sie dürfen keine geschützte Anfrage starten.
Die native Produktivabnahme bleibt für beide Apps offen. Lässt eine App
die Prüfung ihrer effektiven Rechte oder den gebundenen Start nicht zu,
bleibt dieser Einstieg gesperrt. Weder ein Konfigurationsfile noch ein
bestandener Einzeltest ersetzt die Abnahme. Das betrifft auch eine CLI,
deren Start durch den Nutzer außerhalb der App nicht belegt ist.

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

Bei unklarer Sperre, fehlender Isolation, nicht belegter Identität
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
