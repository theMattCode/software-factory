---
ebene: 2
status: ready
---
# Ebene 2: Architektur

```mermaid
flowchart TB
  web[Web-App]
  api[API]
  db[(Datenbank)]
  exp[Legacy-Export]
  web --> api
  api --> db
  db --> exp
```

```mermaid
sequenceDiagram
  participant W as Web-App
  participant A as API
  W->>A: GET /bestellungen
  A-->>W: Liste
```
