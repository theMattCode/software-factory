# ADR-0012 · Lokale Sandbox mit Netzwerkzugriff auf Nachfrage

```mermaid
flowchart TD
  start[Genehmigtes Prüfkommando] --> local[Lokale Sandbox ohne Netz]
  local --> need{Netzwerk erforderlich?}
  need -->|Nein| result[Prüfergebnis auswerten]
  need -->|Ja| ask[Zugriff beim Nutzer anfragen]
  ask -->|Keine Zustimmung| stop[Kein Zugriff, Pflichtprüfung bleibt offen]
  ask -->|Zustimmung| scoped[Nur genehmigten Zugriff in der Sandbox erlauben]
  scoped --> result
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-14](../plan/offene-fragen.yaml).

## Entscheidung

Jede Modellrolle erhält nur den bereinigten Ausschnitt, den sie für ihren
Auftrag benötigt. Projektprüfungen laufen in einer separaten lokalen Sandbox
standardmäßig ohne Netzwerkzugriff. Braucht etwa ein Build eine Abhängigkeit
aus einer Registry, darf die Factory vor dem Zugriff um Zustimmung bitten.

Ohne ausdrückliche Zustimmung bleibt die Verbindung gesperrt. Das gilt auch
bei geschlossenem Chat und für private Nacharbeit. Bleibt ein Pflichtcheck
dadurch unvollständig, darf die Factory den Stand nicht veröffentlichen.

## Grenzen

Die Sandbox bleibt bei einer Ausnahme aktiv. Eine Netzwerkfreigabe erteilt
weder Zugriff auf lokale Zugangsdaten noch eine Erlaubnis zur Veröffentlichung.
Für die Verbindungen der Factory zu Modelldiensten und GitHub gelten weiterhin
die jeweiligen Profil- und Veröffentlichungsregeln.

Für die Rückfrage sind Prüfkommando, Ziel und Zweck vorgesehen. Kann die
Factory den erlaubten Umfang nicht sicher begrenzen, bleibt der Zugriff
gesperrt. Die Geltungsdauer ist in LF-24 zur Entscheidung gestellt.
