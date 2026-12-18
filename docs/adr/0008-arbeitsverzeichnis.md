# ADR-0008 · Eigener Branch je Auftrag und Worktrees bei Parallelbetrieb oder lokalen Änderungen

> [Current release](0023-skills-only.md) · Reserve a separate checkout for each run. Recheck ownership before cleanup.
> [ADR-0022](0022-skills-and-helpers.md) supersedes conflicting historical provisions below.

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
  run --> success{Auftrag erfolgreich?}
  success -->|Nein| keep[Arbeitsverzeichnis behalten]
  success -->|Ja| merged{Merge des zugehörigen PR bestätigt?}
  merged -->|Nein oder unbekannt| keep
  merged -->|Ja| safe{Eigener Worktree, unbenutzt und ohne lokale Änderungen?}
  safe -->|Nein oder unklar| keep
  safe -->|Ja| loss{Verlustfreiheit auch für ignorierte und unverfolgte Daten belegt?}
  loss -->|Nein oder unklar| keep
  loss -->|Ja| remove[Nur diesen Worktree entfernen]
```

Am 16.12.2026 vom Auftraggeber entschieden. Siehe [LF-7 bis LF-9](../plan/offene-fragen.yaml).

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

Die CLI koordiniert die Vergabe je Zielrepository über alle jeweils zugelassenen Einstiege.
Prüfung und Reservierung müssen zusammen erfolgen, damit zwei zeitgleiche
Starts nicht beide denselben Checkout beanspruchen. Der Branch jedes Auftrags
beginnt an seiner festgelegten Basis. Der gerade ausgecheckte Arbeitsbranch
eines anderen Laufs wird nicht automatisch zur Basis.

## Aufbewahrung und Bereinigung

Nach der PR-Erstellung bleibt der Worktree für Nacharbeiten verfügbar.
Der [lokale Hintergrunddienst](0010-hintergrunddienst.md) prüft den Merge-Status
und übernimmt die Bereinigung.
Die Factory entfernt ihn automatisch erst, wenn der Auftrag erfolgreich war
und sie den Merge des zugehörigen PR im richtigen Zielrepository bestätigt hat.
Ein ohne Merge geschlossener PR oder ein unbekannter GitHub-Status reicht
dafür nicht aus. Bei fehlgeschlagenen Aufträgen bleibt der Worktree erhalten.

Die Bereinigung betrifft ausschließlich den von der Factory für diesen Auftrag
angelegten Worktree. Bei unklarer Zuordnung, laufender Nutzung oder lokalen
Änderungen bleibt er erhalten. Zusätzlich unmittelbar vor dem Entfernen
die Verlustfreiheit auch für ignorierte und unverfolgte Dateien prüfen.
Ein sauberer Git-Status genügt nicht. Bei fehlendem Nachweis oder lokalen
Daten mit möglichem Verlust bleibt der Worktree auch nach Neustart erhalten.
Die Factory erzwingt keine Entfernung.
Der ursprüngliche Checkout, der Branch und die lokalen Prüfunterlagen bleiben
von der Bereinigung unberührt.

## Abnahme

Starten zwei Terminalaufrufe und der zum Profil gehörige Skill gleichzeitig drei Aufträge im selben
sauberen Repository, entstehen drei verschiedene Branches. Genau ein Lauf
nutzt den vorhandenen Checkout, die beiden anderen jeweils einen separaten
Worktree. Der Start eines weiteren Laufs verändert weder Branch noch Dateien
des ersten Laufs. Bei gleichnamigen Projekten verschiedener Eigentümer
bleibt die Vergabe unabhängig.

Bei einem einzelnen Auftrag mit lokalen Änderungen startet die Factory ohne
Rückfrage im separaten Worktree. Auch wenn dieselbe Datei vorgemerkte und
weitere Änderungen enthält, bleiben beide Fassungen im ursprünglichen Checkout
erhalten. Das gilt auch bei fehlgeschlagener Worktree-Anlage.

Bei zwei parallelen Aufträgen mit eigenen Worktrees darf der bestätigte Merge
des einen PR nur dessen unbenutzten, sauberen Worktree entfernen. Der Worktree
des fehlgeschlagenen Auftrags bleibt einschließlich aller Dateien erhalten.
