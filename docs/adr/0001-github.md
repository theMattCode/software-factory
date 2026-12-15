# ADR-0001 · GitHub für die Software Factory

```mermaid
flowchart LR
  pr[GitHub Pull Request] --> ci[GitHub Actions]
  ci -->|Dossier| pr
```

- Status: angenommen
- Datum: 2026-12-15
- Entschieden vom Auftraggeber zu [F1](../plan/t1/offene-fragen.yaml)

Die Firma nutzt GitHub. Die Factory veröffentlicht Dossiers über GitHub Actions
direkt im Pull Request. T1 kann die vorhandene GitHub CLI verwenden.
Eine GitLab-Variante (T7) ist vorerst zurückgestellt.
