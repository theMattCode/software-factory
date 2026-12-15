---
ebene: 2
status: ready
---
# Ebene 2: Architektur

```mermaid
flowchart TB
  web[Web-App]
  auth[Auth-Service]
  api[API v2]
  db[(Datenbank)]
  web --> auth
  auth -->|Token| api
  api --> db
```

```mermaid
sequenceDiagram
  participant W as Web-App
  participant S as Auth-Service
  participant A as API
  W->>S: Login
  S-->>W: Token
  W->>A: GET /bestellungen + Token
  A-->>W: Liste
```
