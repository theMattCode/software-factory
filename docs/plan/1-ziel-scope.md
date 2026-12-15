---
ebene: 1
status: ready
---
```mermaid
flowchart LR
  author([PR-Autor]) -->|Änderung| github[GitHub]
  github -->|Workflow| factory[Software Factory]
  factory -->|Dossier-Kommentar| github
  reader([Reviewer]) -->|liest Dossier| github
```

# T1 · Dossier im GitHub-PR

Reviewer und PR-Autoren sollen nach jedem abgeschlossenen internen PR-Lauf mit Dossier das aktuelle Dossier
am selben Kommentar finden. Andere Bot-Kommentare und Beiträge von Menschen bleiben erhalten.
GitLab, das Löschen alter Kommentare und Änderungen an Gate und Freigabe sind ausgeschlossen.
