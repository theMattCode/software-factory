---
ebene: 5
status: entwurf
---
# Ebene 5: Tasks

```mermaid
flowchart LR
  task1[TASK-1 Datenmodell] --> task2[TASK-2 API-Endpunkt]
  task2 --> task3[TASK-3 UI]
```

| ID | Beschreibung | Bezug | Abhängig von |
|---|---|---|---|
| TASK-1 | | AK-1 | – |
| TASK-2 | | AK-1, AK-2 | TASK-1 |
| TASK-3 | | AK-2 | TASK-2 |
