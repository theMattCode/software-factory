---
ebene: 1
status: ready
---
```mermaid
flowchart LR
  chat[Private request] --> app[Codex or Claude Code] --> skills[Seven skills] --> outputs[English work products]
```

# Skills-only release · Scope

Start the workflow in the matching app. Keep target repositories free of
Factory installations. Deliver one entry skill and six independent roles per
app. Use English for all work products, including local records, diagrams,
code, tests, documentation and messages sent to others. Private discussion
may use the user's preferred language. Preserve exact evidence and identifiers.

## Historical design

[ADR-0023](../adr/0023-skills-only.md) and [ADR-0022](../adr/0022-skills-and-helpers.md)
supersede conflicting requirements below. Existing protocol identifiers remain
valid for repository checks.

```mermaid
flowchart LR
  user([Entwickler]) -->|Terminal oder Skill| factory[Lokale Software Factory]
  factory -->|Getrennte Rollen| models[[Codex oder Claude]]
  factory -->|Auftragsbranch| checkout[[Lokales Zielprojekt]]
  factory -->|Geprüfter Stand und PR| github[[GitHub des Zielprojekts]]
  github --> ci[[Bestehende Ziel-CI]]
  team([Projektteam]) -->|Review und Merge| github
  github -->|Kommentare und Merge-Status| factory
```

# Vom Auftrag zum geprüften Pull Request

Entwickler wählen ein bestehendes GitHub-Projekt und beschreiben eine Änderung.
Die lokale Factory plant, implementiert und prüft sie. Das Projektteam erhält
einen PR, der den geprüften Stand benennt. Die Verantwortung für CI, Branchregeln
und Merge bleibt beim Projektteam. Der Auftraggeber entscheidet über Konflikte,
Umfang und Nacharbeit für `itdesign`. Berechtigte Personen geben Änderungen für `itdesign` frei.

## Vorgeschlagene Lieferfolge

1. **0.1 · Einen Auftrag bis zum Pull Request führen.** Terminal und der zum Profil gehörige Skill
   starten denselben lokalen Ablauf. Er endet mit PR-Link und lokalem Prüfstatus
   oder einem nachvollziehbaren Stopp. Die Freigabe für itdesign lässt sich danach
   explizit abfragen. Alle Worktrees bleiben in dieser Version erhalten.
2. **0.2 · Offene PRs weiterbetreuen.** Der über CLI oder Chat gestartete Dienst verarbeitet Kommentare,
   überwacht ausstehende Freigaben, meldet Entscheidungen und räumt nach Merge auf.
   Bis dahin läuft keine unbeaufsichtigte Nacharbeit oder automatische Eskalation.
   Der Pilot für `itdesign` darf daher keine produktive Freigabe erteilen.

## Pilot für 0.1

Zwei freigegebene Testprojekte mit gleichnamigen Branches stehen bereit. Im
ersten soll ein Parser eine leere Eingabe mit einer klaren Fehlermeldung
ablehnen. Die Factory liefert Änderung und Regressionstest auf einem eigenen
Branch. Der Nutzer wählt in der Vorschau Draft oder Ready for review und bestätigt die Veröffentlichung
vor dem ersten Push. Im PR stehen die fachliche Änderung, die volle Commit-ID und drei
Review-Ergebnisse. Das zweite Projekt und beide CI-Konfigurationen bleiben
bytegleich. Ein zweiter Versuch mit fehlendem Security-Review endet lokal
mit Fehlerdossier und ohne weiteren Push. Die Abnahme erfordert beide Ergebnisse.

## Grenzen

Kein GitLab, kein automatischer Merge, keine Installation im Zielprojekt,
keine neuen Hooks, Workflows, Secrets oder Pflichtchecks. Die Factory-CI
prüft allein die Factory. Keine zentrale Datenbank, Synchronisation oder
Sicherung der Laufakten. Modellaufrufe können externe Dienste erreichen.

Die [Architektur](2-architektur.md), [Stories](3-features.md),
[Testfälle](4-tests.md) und [Aufgaben](5-tasks.md) konkretisieren die
[Entscheidungen LF-1 bis LF-30](offene-fragen.yaml). Der Zielrahmen steht.
Die Lieferfolge ist freigegeben. Die [Aktionsfreigaben](../adr/0021-aktionsfreigaben.md)
gelten gleichermaßen für das Terminal und den Start im passenden Chat.
Die Factory trennt beide Profile in allen eigenen Abläufen. Direkte Aktionen
der Apps außerhalb dieser Abläufe verbleiben in deren Verantwortungsbereich.
