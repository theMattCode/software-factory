# ADR-0019 · Lokaler Vermittler für geschützte Laufakten

```mermaid
flowchart LR
  cli[CLI und Skills] <-->|Begrenzte Anfragen| broker
  service[Optionaler PR-Dienst] <-->|Begrenzte Anfragen| broker
  core[Ablaufsteuerung] <-->|Auftragsbezogene Anfragen| broker
  subgraph trust [Eigene Betriebssystemgrenze]
    broker[Vermittler] <--> files[(Laufakten und Journal)]
  end
```

Stand 17.12.2026. Technischer Vorschlag zur Umsetzung von
[LF-15 und LF-21](../plan/offene-fragen.yaml), noch ohne Umsetzungsfreigabe.

## Begründung

Ein Filter im Skill würde die Daten erst nach der Übergabe an den Client
einschränken. Auch eine CLI mit denselben Dateirechten wie der Chat könnte
direkte Lesezugriffe nicht verhindern. Ein lokaler Vermittler bündelt
Speicherzugriff, Empfängerprüfung und Prüfung des Nutzerauftrags.

## Lebensdauer und Rechte

Beim ersten geschützten Zugriff startet der lokale Client den Vermittler
bei Bedarf. Eine Betriebssystemsperre sichert pro Nutzer und lokaler Ablage
eine aktive Instanz. Parallele Aufrufer verbinden sich mit derselben Instanz.
Der Vermittler bleibt aktiv, solange verbundene Clients oder laufende
Vorgänge ihn benötigen. Nach dem letzten Auftrag und der letzten Verbindung
schließt er das Journal und gibt die Sperre frei. Die reine Versionsabfrage
erfordert keinen Vermittler. Der Vermittler überwacht selbst keine PRs und
startet den [PR-Dienst](0010-hintergrunddienst.md) nur auf Nutzerauftrag.

Das Betriebssystem muss den Dateizugriff auf den Vermittler beschränken.
Die lokale Prozesskommunikation prüft die Identität des Gegenübers unabhängig
von übergebenen Parametern. Jede Anfrage benötigt zusätzlich einen passenden
Auftrag für Aktion, Projekt und Lauf. Für die gemeinsame Übersicht liefert
der Vermittler ausschließlich die [zulässige Sicht](0018-profiltrennung.md).
Für dienstweite Steuerbefehle gilt der belegte Auftrag zur konkreten Aktion.
Ein gültiger Client allein erhält weder Vollzugriff noch Schreibrechte.

## Ausfall

Bei unklarer Sperre, fehlender Isolation, nicht belegter Identität oder
Ausfall gibt es keinen direkten Ersatzweg zu den Dateien und keine
geschützte Aktion. Ohne Vermittler ist auch keine verlässliche Anzahl
verfügbar. Der Client zeigt dann nur eine lokale neutrale Störungsmeldung.
Ein neuer Vermittler prüft das Journal vor geschützten Änderungen.
Nur die in [ADR-0013](0013-wiederaufnahme.md) beschriebenen Starts dürfen
unterbrochene Aufträge fortsetzen. Bereits ausgelöste externe Aktionen werden
vor Wiederholung abgeglichen.
