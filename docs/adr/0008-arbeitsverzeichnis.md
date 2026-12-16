# ADR-0008 · Eigener Branch je Auftrag und Worktrees für parallele Läufe

```mermaid
flowchart TD
  start[Auftrag] --> reserve{Läuft bereits ein Auftrag im selben Repository?}
  reserve -->|Nein| clean{Checkout sauber?}
  clean -->|Ja| checkout[Bestehender Checkout mit eigenem Branch]
  clean -->|Nein| pending[Offene Entscheidung LF-8]
  reserve -->|Ja| worktree[Neuer Worktree mit eigenem Branch]
  checkout --> run[Auftrag im zugewiesenen Verzeichnis ausführen]
  worktree --> run
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-7](../plan/offene-fragen.yaml).

## Entscheidung

Jeder Auftrag bekommt einen eigenen Branch. Der erste Lauf verwendet den
bestehenden Checkout. Solange ein Lauf im selben Zielrepository aktiv ist,
erhält jeder weitere Lauf einen eigenen Git-Worktree. Ein Auftrag in einem
anderen Repository kann zeitgleich dessen bestehenden Checkout verwenden.

Die CLI koordiniert die Vergabe je Zielrepository über alle drei Einstiege.
Prüfung und Reservierung müssen zusammen erfolgen, damit zwei zeitgleiche
Starts nicht beide denselben Checkout beanspruchen. Der Branch jedes Auftrags
beginnt an seiner festgelegten Basis. Der gerade ausgecheckte Arbeitsbranch
eines anderen Laufs wird nicht automatisch zur Basis.

## Abnahme

Starten Terminal, Codex und Claude gleichzeitig drei Aufträge im selben
sauberen Repository, entstehen drei verschiedene Branches. Genau ein Lauf
nutzt den vorhandenen Checkout, die beiden anderen jeweils einen separaten
Worktree. Der Start eines weiteren Laufs verändert weder Branch noch Dateien
des ersten Laufs. Bei gleichnamigen Projekten verschiedener Eigentümer
bleibt die Vergabe unabhängig.

Der Umgang mit bereits vorhandenen lokalen Änderungen vor dem ersten Lauf
ist unter [LF-8](../plan/offene-fragen.yaml) offen.
