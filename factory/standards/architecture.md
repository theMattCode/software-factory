# Standard: Architektur-Review

Befunde verweisen auf eine Regel-ID.

| ID | Regel |
|---|---|
| A1 | Die Änderung entspricht dem genehmigten Plan (Ebene 2) und den gültigen ADRs. Abweichungen ohne neues ADR sind ein Befund. |
| A2 | Abhängigkeiten laufen nur in die erlaubte Richtung (Schichten/Module laut Ebene 2). Zyklen sind verboten. |
| A3 | Öffentliche Schnittstellen sind versioniert; Breaking Changes sind im Plan begründet. |
| A4 | Neue Laufzeit-Abhängigkeiten, Datenbanken oder Dienste nur mit ADR. |
| A5 | NFRs aus Ebene 2 (Performance, Skalierung, Betrieb, Beobachtbarkeit) sind adressiert. |
| A6 | Schaubilder stimmen mit dem Code überein. Ein veraltetes Diagramm ist ein Befund (Drift). |
| A7 | Hohe Kohäsion, geringe Kopplung; keine Logik an falscher Stelle (z. B. Fachlogik im Controller). |
| A8 | Fehlerbehandlung und Resilienz an Systemgrenzen (Timeouts, Retries, Idempotenz). |

Im Plan-Review (Stufe `plan`) prüfst du A1–A5 gegen Ebene 1–2 und die ADRs: Ist die Architektur tragfähig, vollständig und begründet?
