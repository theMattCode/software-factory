# ADR-0008 · Eigener Branch je Auftrag und Worktrees bei Parallelbetrieb oder lokalen Änderungen

```mermaid
flowchart TD
  start[Auftrag] --> reserve{Läuft bereits ein Auftrag im selben Repository?}
  reserve -->|Nein| clean{Checkout sauber?}
  clean -->|Ja| checkout[Bestehender Checkout mit eigenem Branch]
  clean -->|Nein| worktree[Eigenen Worktree mit neuem Branch anlegen]
  reserve -->|Ja| worktree
  checkout --> run[Auftrag im zugewiesenen Verzeichnis ausführen]
  worktree -->|Erfolg| run
  worktree -->|Fehler| stop[Anhalten und bestehenden Checkout unverändert lassen]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-7 und LF-8](../plan/offene-fragen.yaml).

## Entscheidung

Jeder Auftrag bekommt einen eigenen Branch. Die Factory verwendet den bestehenden
Checkout nur, wenn er sauber ist und im selben Zielrepository kein anderer
Factory-Lauf aktiv ist. Andernfalls legt sie automatisch einen eigenen
Git-Worktree auf der vereinbarten Commit-Basis an.

Lokale Änderungen umfassen bereits zum Commit vorgemerkte Änderungen, weitere
Änderungen im Arbeitsverzeichnis und neue, nicht ignorierte Dateien. Die Factory
lässt den ursprünglichen Branch, den Index und die Dateien unverändert. Sie
übernimmt diese Änderungen weder in den neuen Worktree noch in den Auftrag.
Sie legt keinen Stash an und erstellt keinen Sicherungscommit. Scheitert die
Anlage des Worktrees, hält sie an und meldet den Fehler.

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

Bei einem einzelnen Auftrag mit lokalen Änderungen startet die Factory ohne
Rückfrage im separaten Worktree. Auch wenn dieselbe Datei vorgemerkte und
weitere Änderungen enthält, bleiben beide Fassungen im ursprünglichen Checkout
erhalten. Das gilt auch bei fehlgeschlagener Worktree-Anlage.
