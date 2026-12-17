# ADR-0012 · Lokale Sandbox mit Netzwerkzugriff auf Nachfrage

```mermaid
flowchart TD
  start[Genehmigtes Prüfkommando] --> local[Native Sandbox ohne Netz]
  local --> need{Netzwerk erforderlich?}
  need -->|Nein| result[Prüfergebnis auswerten]
  need -->|Ja| match{Passende Freigabe im aktuellen Lauf?}
  match -->|Ja| scoped
  match -->|Nein| ask[Zugriff beim Nutzer anfragen]
  ask -->|Keine Zustimmung| stop[Kein Zugriff, Pflichtprüfung bleibt offen]
  ask -->|Zustimmung| scoped[Nur genehmigten Zugriff in der Sandbox erlauben]
  scoped --> result
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-14 und LF-24](../plan/offene-fragen.yaml).

## Entscheidung

Jede Modellrolle erhält nur den bereinigten Ausschnitt, den sie für ihren
Auftrag benötigt. Projektprüfungen laufen in der nativen Sandbox der jeweiligen App gemäß [LF-27](0019-vermittler.md)
standardmäßig ohne Netzwerkzugriff. Braucht etwa ein Build eine Abhängigkeit
aus einer Registry, darf die Factory vor dem Zugriff um Zustimmung bitten.

Ohne ausdrückliche Zustimmung bleibt die Verbindung gesperrt. Das gilt auch
bei geschlossenem Chat und für Nacharbeit für themattcode. Bleibt ein Pflichtcheck
dadurch unvollständig, darf die Factory den Stand nicht veröffentlichen.

## Grenzen

Die Sandbox bleibt bei einer Ausnahme aktiv. Eine Netzwerkfreigabe erteilt
weder Zugriff auf lokale Zugangsdaten noch eine Erlaubnis zur Veröffentlichung.
Für die Verbindungen der Factory zu Modelldiensten und GitHub gelten weiterhin
die jeweiligen Profil- und Veröffentlichungsregeln.

Für die Rückfrage sind Prüfkommando, Argumente, Netzwerkziel, Zweck und Prüfstand vorgesehen. Kann die
Factory den erlaubten Umfang nicht sicher begrenzen, bleibt der Zugriff
gesperrt.

## Geltungsdauer

Vor jeder Wiederholung vergleicht die Factory die erteilte Freigabe mit
dem aktuellen Lauf, Prüfkommando, den Argumenten, dem Netzwerkziel, dem
Zweck und dem Prüfstand. Stimmen alle Angaben überein, entfällt die erneute
Rückfrage. Bei einer Abweichung oder einem unklaren Abgleich muss der Nutzer
vor dem Zugriff erneut zustimmen.

Die Freigabe endet mit dem Lauf. Auch ein paralleler Auftrag im selben
Repository braucht eine eigene Zustimmung. Ein neuer Commit erfordert
selbst innerhalb desselben Laufs eine neue Freigabe.
