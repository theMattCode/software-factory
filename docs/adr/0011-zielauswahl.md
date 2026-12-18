# ADR-0011 · Zielrepository im Workspace erkennen

> [Current release](0023-skills-only.md) · Resolve the target in chat. Ask when the repository or base is ambiguous.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

```mermaid
flowchart TD
  input[Auftrag und lokaler Workspace] --> match{Eindeutiger Checkout und GitHub-Ziel?}
  match -->|Ja| base[Standardbranch des Ziels ermitteln]
  match -->|Nein| ask[Auswahl lokal erfragen]
  ask -->|Ein Ziel gewählt| base
  base --> confirm{Ziel und Basis bestätigt?}
  confirm -->|Ja| profile[Profil für dieses Ziel klären]
  confirm -->|Nein oder unklar| stop[Anhalten]
  ask -->|Keine Auswahl| stop
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-13](../plan/offene-fragen.yaml).

## Entscheidung

Terminal, Codex und Claude nutzen dieselbe [CLI](0006-cli-und-skills.md).
Sie erhält den Auftrag über die Standardeingabe und liefert strukturiert
Lauf-ID und Status im erlaubten Kontext. Variante B ergänzt die Erkennung
des aktuellen Checkouts um Workspaces, deren Wurzel selbst kein Git-Repo ist.

Die CLI leitet aus dem Auftrag und dem verfügbaren lokalen Kontext einen
Zielvorschlag ab. Hinweise sind etwa ein genannter Repositoryname, ein
referenzierter Dateipfad, die aktuelle Dateiauswahl oder das Arbeitsverzeichnis.
Sie ordnet Hinweise dem tatsächlichen Git-Checkout und dem GitHub-Ziel zu.
Ordnername und Reihenfolge der Checkouts allein entscheiden die Auswahl nicht.

Bei fehlenden oder widersprüchlichen Hinweisen, mehreren plausiblen Zielen
oder unklarem Remote fragt die CLI lokal nach. Ein Auftrag hat ein Ziel.
Auch bei einem eindeutigen Vorschlag bestätigt der Nutzer Checkout,
GitHub-Ziel und dessen Standardbranch als Basis. Ohne Bestätigung bleibt
der Auftrag angehalten. Die Auswahl erteilt keine Erlaubnis zum Push.

## Grenzen und Beispiel

Die Ermittlung läuft lokal vor der [Profilwahl](0007-profilzuordnung.md).
Sie benötigt keinen Factory-Modellaufruf. Weder die Liste der Nachbarprojekte
noch deren Inhalte werden dafür an einen Modelldienst übermittelt. Für
Rückgaben an Skills gelten die [Empfängerregeln aus LF-21](0018-profiltrennung.md).
Bis Ziel, Basis und Profil geklärt sind, bleiben alle Checkouts unverändert.

Unter einem gemeinsamen Ordner liegen etwa `frontend/` und `backend/`.
Ein Auftrag zu `frontend/src/calendar.ts` schlägt das Frontend vor.
Verweist der Auftrag auf eine Datei in beiden Projekten oder lässt sich
„Kalender korrigieren“ keinem Projekt eindeutig zuordnen, folgt eine Rückfrage.
