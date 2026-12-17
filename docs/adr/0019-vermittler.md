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
Konkurrierende Prozesse verwenden eine nicht blockierende Betriebssystemsperre
je Ablage. Ist sie belegt oder unklar, bleibt die Aktion gesperrt. Innerhalb
eines Prozesses teilen parallele Zugriffe auf dieselbe Ablage die Sperre.
Das Laufjournal ist stets zusätzlich an genau einen Lauf gebunden.
Unterschiedliche Läufe dürfen keinen gemeinsamen Journalschreiber nutzen.
Nach dem letzten Zugriff und Vorgang schließt das Journal vor Sperrfreigabe.
Vor Änderungen Journal und Sollstand prüfen. Es gibt keinen direkten Ersatzweg
zu den Dateien. Für Ausgaben gilt [ADR-0018](0018-profiltrennung.md).

## Protokollierung der Dienststeuerung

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
