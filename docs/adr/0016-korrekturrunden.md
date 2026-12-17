# ADR-0016 · Befunde beheben und unabhängig nachprüfen

```mermaid
flowchart TD
  checks[Prüfungen bestanden] --> reviews[Drei unabhängige Reviews]
  reviews -->|Nachweis ungültig oder fehlt| stop[Übergang gesperrt]
  reviews -->|Keine offenen Befunde| next[Weitere Freigaberegeln prüfen]
  reviews -->|Offene Befunde| limit{Drei Korrekturrunden erfolglos?}
  limit -->|Ja| ask[Anhalten und Nutzer fragen]
  limit -->|Nein| assess[Zuständige Rolle bewertet Befunde]
  assess -->|Berechtigt| fix[Ursache beheben]
  assess -->|Bestritten| reason[Begründung zur Nachprüfung vorlegen]
  assess -->|Unklar oder nicht lösbar| ask
  fix --> rerun[Prüfungen erneut ausführen]
  reason --> rerun
  rerun -->|Bestanden| checks
  rerun -->|Fehler| stop
```

Am 17.12.2026 vom Auftraggeber entschieden. Siehe [LF-19](../plan/offene-fragen.yaml).

## Entscheidung

In beiden Profilen gilt für Plan, Code und spätere Nacharbeit derselbe
Grundsatz. Alle berechtigten Befunde werden behoben. Minor, Major und
Blocker bestimmen die Dringlichkeit. Jeder offene Befund einer einzelnen
Rolle hält den Übergang zur Umsetzung oder Veröffentlichung auf.

Die zuständige Rolle behebt die Ursache im Plan, im Testdesign oder im Code.
Bei einem vermuteten Fehlalarm begründet sie ihren Einwand. Sie darf den
Befund nicht selbst schließen. Die unabhängige Nachprüfung klärt, ob er
behoben oder nachweislich unbegründet ist. Offene Punkte bleiben auch bei
einem neuen Commit sichtbar. Die Laufakte dokumentiert die Ergebnisse.

## Korrekturrunden und Einzelfall

Die Erstprüfung zählt nicht als Korrekturrunde. Eine Runde umfasst die
Bearbeitung der Befunde, die anwendbaren Checks und drei neue unabhängige
Reviews der betroffenen Phase. Ändert sich der Plan, müssen auch abhängige
Nachweise neu erbracht werden. Die [Wiederaufnahme](0013-wiederaufnahme.md)
setzt den Rundenzähler nicht zurück.

Nach drei erfolglosen Korrekturrunden hält die Factory an. Bei unklaren
oder nicht lösbaren Befunden fragt sie früher nach. Sie legt die offenen
Punkte, bisherigen Versuche und verbleibenden Risiken zur Entscheidung vor.
Der Nutzer entscheidet über den konkreten Fall. Ohne Entscheidung bleibt
der Übergang gesperrt. Es gibt keine pauschale Ausnahme für einen Schweregrad
und keine Übertragung einer Einzelentscheidung auf weitere Aufträge.

Die Regeln für [externe PR-Kommentare](0009-review-kommentare.md) bleiben
bestehen. Im Profil `itdesign` erfordert die Umsetzung eines solchen Vorschlags
weiterhin die Zustimmung des Nutzers.
