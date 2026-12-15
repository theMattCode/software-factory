---
ebene: 2
status: entwurf
---
# Ebene 2: Architektur

## Container (C4 Level 2)

```mermaid
flowchart TB
  web[Web-App]
  api[API]
  db[(Datenbank)]
  web --> api
  api --> db
```

## Datenfluss und Trust Boundaries (Threat Model)

```mermaid
flowchart LR
  subgraph extern [Internet - nicht vertrauenswürdig]
    client([Client])
  end
  subgraph intern [Internes Netz]
    api2[API]
    db2[(Datenbank)]
  end
  client -->|HTTPS, Token| api2
  api2 -->|SQL, Least Privilege| db2
```

## Bedrohungen (STRIDE)
| Bedrohung | Ort | Maßnahme |
|---|---|---|
| | | |

## NFRs
<!-- Performance, Skalierung, Betrieb, Beobachtbarkeit -->

## Entscheidungen
<!-- Verweise auf ADRs in docs/adr/ -->
