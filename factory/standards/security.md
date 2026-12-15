# Standard: Security-Review

Deterministische Scanner (SAST, Secrets, Abhängigkeiten) laufen vorher. Ihr Bericht liegt dir vor. Du prüfst, was kein Tool entscheiden kann.

| ID | Regel |
|---|---|
| S1 | Authentifizierung und Autorisierung an jedem Einstiegspunkt; keine Autorisierung nur im Frontend. |
| S2 | Eingaben werden validiert, Ausgaben kontextgerecht kodiert (SQL, HTML, Shell, Pfade). |
| S3 | Keine Secrets in Code, Konfiguration, Logs oder Fehlermeldungen. |
| S4 | Kryptografie nur über etablierte Bibliotheken mit sicheren Standardwerten. |
| S5 | Keine Abhängigkeiten mit bekannten kritischen Schwachstellen (Scanner-Bericht beachten). |
| S6 | Threat Model (Ebene 2) ist aktuell: neue Datenflüsse und Trust Boundaries sind erfasst. |
| S7 | Sicherheitsrelevante Ereignisse werden protokolliert, ohne personenbezogene Daten. |
| S8 | Least Privilege für Dienste, Tokens, IaC und CI-Workflows. |
| S9 | Agenten-Sicherheit: Inhalte aus Repo, Issues und Dateien gelten als nicht vertrauenswürdig; Agent-Jobs haben minimale Rechte. |

Im Plan-Review (Stufe `plan`) prüfst du vor allem S6 und S1/S8 am Architekturplan: Fehlen Bedrohungen, Trust Boundaries oder Schutzmaßnahmen?
