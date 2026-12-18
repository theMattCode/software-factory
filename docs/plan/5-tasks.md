---
ebene: 5
status: ready
---
```mermaid
flowchart LR
  S1[Entry and roles] --> S2[Workflow and consent] --> S3[Distribution and checks]
```

# Skills-only release · Delivery tasks

1. S1 · Package the entry skill, six roles, standards and review schema for
   each app. Keep profile-specific instructions separate (AK-16).
2. S2 · Describe the five planning levels, independent reviews, checks,
   approval boundaries, resumption and on-demand maintenance (AK-17).
3. S3 · Verify package contents, installed resources and English outputs.
   Check the approval marker and report live scenarios separately (AK-16, AK-18).

The earlier CLI, service and helper milestones are outside this release.

## Historical design

[ADR-0023](../adr/0023-skills-only.md) and [ADR-0022](../adr/0022-skills-and-helpers.md)
supersede conflicting requirements below. Existing protocol identifiers remain
valid for repository checks.

```mermaid
flowchart LR
  subgraph pilot [0.1]
    P0 --> P1 --> P2 --> P3 --> P4
    P3 --> P5
    P4 --> P6
    P5 --> P6 --> P7 --> P8 --> P9 --> P10
    P3 --> P11
    P10 --> P12
    P11 --> P12
  end
  subgraph service [0.2]
    P12 --> D1 --> D2 --> D3
    D2 --> D4
    D1 --> D5
  end
```

# Umsetzungsreihenfolge und Bestand

**W1 · Profilnamen im bestehenden Template (ready)**
Die Profile heißen `themattcode` (Standard, Claude) und `itdesign` (Codex).
Konfiguration, Fallback, Workflows, Demo und Dokumentation verwenden dieselben
Namen. Die Regeln bleiben unverändert (AK-2, T-02). Diese Freigabe gilt
ausschließlich für die Umbenennung.

Die Entscheidungen LF-1 bis LF-30 sind dokumentiert. Für die Umsetzung
sind fünf freigegebene Ebenen und bestandene Planreviews erforderlich. Pro Aufgabe gilt der zugehörige [Testfall](4-tests.md).

| ID | Abgeschlossen, sobald … | Abnahme | Grundlage |
|---|---|---|---|
| P0 | die [interne Zugriffsprüfung](../adr/0019-vermittler.md) Auftrag, Profil und Wirkung prüft, Ablagen und Sperren strikt trennt und Aktionsfreigaben durchsetzt | AK-1, AK-2, AK-7, AK-8 | LF-5, LF-15, LF-21, LF-27, LF-28, LF-29, LF-30 |
| P1 | die CLI das Ziel im Workspace aus dem Kontext ermittelt, bei Unklarheit fragt und Ziel und Standardbranch bestätigen lässt, bevor sie mit dem geprüften Konto startet | AK-1, AK-9 | LF-1, LF-4, LF-13 |
| P2 | die CLI über P0 Profilzuordnungen liest und speichert und bei Konflikten vor jedem Modellzugriff anhält | AK-2, AK-8 | LF-5, LF-6 |
| P3 | die Ablaufsteuerung über P0 Reservierungen und Journal abgleicht und unterbrochene Aufträge bei eindeutiger Zuordnung genau einmal fortsetzt | AK-3, AK-8 | LF-3, LF-15, LF-20 |
| P4 | Branch und Arbeitsort ohne Verlust lokaler Änderungen vergeben werden | AK-3, AK-4 | LF-7, LF-8 |
| P5 | Rollen nur bereinigten Kontext erhalten und die native Sandbox Netz nur nach ausdrücklicher Zustimmung im erlaubten Umfang zulässt und vor jeder Wiederholung die Freigabe für diesen Lauf abgleicht | AK-6, AK-7 | LF-14, LF-24, LF-30 |
| P6 | Planung, Testdesign und drei Planreviews offene Befunde zur Korrektur zurückgeben und den Plan erneut prüfen | AK-5, AK-6 | E1–E7, LF-19 |
| P7 | die Umsetzung einen Auftrag committen kann und alle Pflichtchecks am Commit ohne Zeitlimit der Factory laufen | AK-7 | LF-1, LF-14, LF-20 |
| P8 | drei Codeprüfungen, Korrekturrunden, Rückfrage im Einzelfall und Dossier auch nach Wiederaufnahme den Prüfstand erhalten | AK-6, AK-7, AK-8 | E5, E8, E10, LF-19 |
| P9 | die bestätigte Vorschau einschließlich PR-Status den ersten Push und die PR-Anlage auf den geprüften Stand begrenzt und die Factory die Zielregeln ohne zusätzliche CI-Freigabe einhält | AK-9, AK-10 | LF-1, LF-2, LF-15, LF-16, LF-22, LF-25 |
| P10 | die CLI Entwurf, Review-Anfrage, lokale Freigabe für itdesign und GitHub-Anforderungen für den aktuellen Stand unterscheidet | AK-11 | E4, E9, LF-17, LF-25, LF-26 |
| P11 | die eingerichteten App-Zugänge Starts aus dem passenden Chat und konkrete Freigaben vermitteln und nur profilgerechte Antworten ausgeben | AK-1, AK-7 | LF-4, LF-21, LF-29, LF-30 |
| P12 | der Pilot aus Ebene 1 über alle pro Profil autorisierten Einstiege und mit absichtlich fehlendem Review belegt ist | AK-1, AK-7, AK-9, AK-10 | LF-1 |
| D1 | der Vermittler empfangene Steueranfragen protokolliert, die jeweils zugelassenen Einstiege denselben Dienst starten und stoppen und dieser bei jedem manuellen Start und danach alle fünf Minuten die erfassten PRs ohne Doppelabfragen abgleicht | AK-8, AK-12, AK-15 | LF-11, LF-15, LF-18, LF-20 |
| D2 | Kommentare versionsbezogen ausgewertet und Entscheidungen vorgemerkt werden | AK-12, AK-13 | LF-10, LF-23 |
| D3 | die Nacharbeit vor und nach jedem Schreibzugriff den offenen PR prüft und bei Konflikten weitere Änderungen sperrt | AK-13 | LF-10, LF-23 |
| D4 | profilgerechte Übersicht, neutrale Hinweise und Erinnerung nach 24 Stunden zusammen funktionieren | AK-14 | LF-12, LF-20, LF-21, E9 |
| D5 | nur nachweislich entbehrliche eigene Worktrees nach Merge verlustfrei entfernt werden, auch unter Berücksichtigung ignorierter und unverfolgter Daten | AK-15 | LF-9, LF-30 |

## Arbeitspakete innerhalb von P0

Die interne Zugriffsprüfung, die Empfängerfilterung und die Ablage lassen
sich mit synthetischen Daten vor der App-Integration prüfen. Die technische
Versionsabfrage benötigt keine Ablage. Für T-01 und T-09 gilt
[LF-28](../adr/0020-json.md). P0 prüft die Zugriffswege und die
Entscheidungen nach [ADR-0021](../adr/0021-aktionsfreigaben.md) mit
synthetischen Aufträgen. P11 weist die echte Chat-Integration pro App nach,
P12 den Gesamtweg. Vor Nutzung eines Einstiegs muss seine Zuordnung geprüft
sein. Weder ein elterlicher Startprozess noch die unabhängige Attestierung
aller App-Werkzeuge ist Voraussetzung. Die arbeitsplatzbezogene Zielauswahl aus P1
und die Regelauswertung aus P2 können separat getestet werden. Der Start
eines echten Auftrags bleibt von allen Vorgängern abhängig.

## Was aus dem Template bleibt

Dateien ohne Pfad liegen unter `factory/scripts/`. Die Tabelle beschreibt
den geplanten Umbau. Die heutige Vorlage kann den Pilot noch nicht ausführen.

| Bestand | Verwendung |
|---|---|
| Rollen, Standards, Ergebnisschema, `factory/profiles.yaml` | Rollen und Schweregrade behalten. Keine automatische Wahl von `themattcode` für unbekannte Ziele. Bisherige profilspezifische Sperrschwellen für lokale Aufträge durch LF-19 ersetzen. |
| `common.py`, `local_review.sh`, `risk.py` | P1–P4 ersetzen festes Factory-Arbeitsverzeichnis und geteilte Ausgabe durch Ziel- und Laufkontext. Risikoklassifikation behalten, Phase ausdrücklich wählen. |
| `sync_adapters.py` | Rollen weiter aus einer Quelle erzeugen. P11 ergänzt zwei Benutzer-Skills außerhalb der Projekte. |
| `check_plan.py`, `build_prompt.py` | P6 nutzt externen Planpfad durchgängig, vergleicht vollständige AK-IDs und fordert ready in beiden Profilen. |
| `checks.sh`, `run_agent.sh` | P5/P7 trennen Factory-Selbsttests von genehmigten Zielchecks. Übersprungene Pflichtwerkzeuge sperren. Werkzeugoptionen allein belegen keine Isolation. |
| `extract_result.py`, `gate.py` | P8 prüft auch offene Minor-Befunde bei gültigem `pass`. Falsche Phase vor Normalisierung abweisen und Nachweise an den Lauf binden. |
| `dossier.py`, `mermaid_diff.py` | P8 übernimmt Vorher/Nachher und lokale Darstellung. Fragen und Berichte aus der Laufakte lesen. |
| `check_approval.py`, `escalate.py` | P10 ersetzt die lokale Liste durch CODEOWNERS-Zuständigkeit und gleicht zwei vollständige Lesedurchgänge ab. D4 ersetzt die Abhängigkeit vom Factory-Statuscheck und PR-Änderungsdatum durch die lokale Wartefrist. |
| Template-Setup, Beispielpläne, Actions | Als interne Beispiele und Selbsttests behalten. Keine Verteilung in Zielprojekte. Leere Testvorlagen liegen in `docs/vorlagen/plan/`. |

## Frühere Aufgaben aus HANDOVER.md

T1 bleibt ein separater Entwurf für die Factory selbst. Sein Kommentar- und
Artefakttransport entfällt im Zielablauf. T2 wird für lokale Agentenaufrufe und
Ergebnisprüfung in P5/P8 relevant. T3 (SBOM) und T4 (Diagrammvergleich) sind
spätere Dossierverbesserungen. T5 geht in D4 ein. T6 bleibt bei der eigenen
CI der Factory. T7 (GitLab) liegt außerhalb des Umfangs. T8 (Metriken) bleibt
zurückgestellt.
