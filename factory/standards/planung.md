# Standard: Planung in Ebenen

Geplant wird von oben nach unten. Jede Ebene ist eine Datei in `docs/plan/`, beginnt mit einem Schaubild (Mermaid) und hat eine Definition of Ready (DoR). Was die DoR nicht erfüllt, geht ins Refinement, nicht in die Umsetzung.

| Ebene | Datei | Pflicht-Schaubild | Definition of Ready |
|---|---|---|---|
| 1 Ziel und Scope | `1-ziel-scope.md` | Kontextdiagramm (C4 Level 1) | Ziel, Nicht-Ziele, Stakeholder benannt |
| 2 Architektur | `2-architektur.md` | C4 Container + Datenfluss mit Trust Boundaries | Bausteine, Schnittstellen, NFRs; Entscheidungen als ADR in `docs/adr/` |
| 3 Features | `3-features.md` | Sequenz- oder Zustandsdiagramm | Jede Story hat Akzeptanzkriterien mit ID `AK-<n>` |
| 4 Tests | `4-tests.md` | Abdeckungsmatrix AK → Testfall | Jedes `AK-<n>` aus Ebene 3 ist mindestens einem Testfall zugeordnet |
| 5 Tasks | `5-tasks.md` | Abhängigkeitsgraph | Tasks klein, abgeschlossen, mit Bezug auf AK-IDs |

Jede Datei trägt im Frontmatter `status: entwurf` oder `status: ready`.

## Refinement

- Annahmen und offene Fragen werden nie stillschweigend getroffen, sondern in `docs/plan/offene-fragen.yaml` eingetragen.
- Bei kritischen Punkten (Security, Datenmodell, Schnittstellen) ist Annehmen verboten: `kritisch: true`.
- Zu jeder Frage legt der Planer 2–3 Optionen mit Vor- und Nachteilen vor, wenn möglich als Skizze.
- Die Entscheidung trifft der Mensch. Sie wird in `entscheidung` festgehalten, auf Architekturebene zusätzlich als ADR.
- Nach `max_rounds` (Standard 3) Runden ohne Klärung wird eskaliert: Frage zurückstellen oder Scope verkleinern.

## Rückkopplung

Ein Befund, dessen Ursache im Plan liegt, wird nicht im Code „wegrepariert“. Er trägt `plan_level` und geht an diese Ebene zurück.

## Trennung

Testfälle (Ebene 4) entstehen vor dem Code und in einer anderen Session als die Implementierung (Rolle `test-designer`).
