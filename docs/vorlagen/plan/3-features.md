---
ebene: 3
status: entwurf
---
# Ebene 3: Features

```mermaid
sequenceDiagram
  actor N as Nutzer
  participant W as Web-App
  participant A as API
  N->>W: Aktion
  W->>A: Anfrage
  A-->>W: Ergebnis
  W-->>N: Anzeige
```

## Story: <Titel>
Als <Rolle> möchte ich <Ziel>, damit <Nutzen>.

Akzeptanzkriterien:
- **AK-1:** <prüfbares Kriterium>
- **AK-2:** <prüfbares Kriterium, auch Fehlerfall>
