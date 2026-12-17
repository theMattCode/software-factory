# Review-Dossier · Profil `itdesign` · Stufe `code`

## Ampel

| Station | Ergebnis | Blocker | Major | Minor |
|---|---|---|---|---|
| Deterministische Checks | ✅ | | | |
| Architektur-Review | ✅ | 0 | 0 | 1 |
| Security-Review | ❌ | 0 | 1 | 1 |
| Qualitäts-Review | ❌ | 0 | 1 | 0 |

**Maschinelles Gate:** ❌ FAIL
**Prüftiefe:** full · **Risiko-Tags:** architecture, authz · **Menschliche Freigabe:** **Pflicht**

## Vorher / Nachher

### Diagramme: `docs/plan/2-architektur.md` (Diagramm 1)
Neu: 1 · Geändert: 1 · Entfernt: 1

```mermaid
flowchart TB
  web[Web-App]
  auth[Auth-Service]
  api[API v2]
  db[(Datenbank)]
  exp[Legacy-Export]
  web --> auth
  auth -->|Token| api
  api --> db
  web -.-> api
  db -.-> exp
  classDef neu fill:#EAF3DE,stroke:#3B6D11,color:#173404
  classDef geaendert fill:#FAEEDA,stroke:#854F0B,color:#412402
  classDef entfernt fill:#FCEBEB,stroke:#A32D2D,color:#501313,stroke-dasharray:5 5
  class auth neu
  class api geaendert
  class exp entfernt
  linkStyle 0 stroke:#3B6D11,stroke-width:2px
  linkStyle 1 stroke:#3B6D11,stroke-width:2px
  linkStyle 3 stroke:#A32D2D,stroke-dasharray:5 5
  linkStyle 4 stroke:#A32D2D,stroke-dasharray:5 5
```

### Diagramme: `docs/plan/2-architektur.md` (Diagramm 2)

**Vorher**

```mermaid
sequenceDiagram
  participant W as Web-App
  participant A as API
  W->>A: GET /bestellungen
  A-->>W: Liste
```

**Nachher**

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

## Befunde

| | ID | Reviewer | Regel | Stelle | Befund |
|---|---|---|---|---|---|
| 🟠 major | quality-1 | quality | Q1 | – | AK-4 (abgelaufenes Token) ohne Testfall |
| 🟠 major | security-1 | security | S1 | `src/api/routes.py:118` | Admin-Export ohne Rollenprüfung _(akzeptiert)_ |
| 🔹 minor | architecture-1 | architecture | A8 | `src/api/auth_client.py:42` | Kein Timeout für Aufruf Auth-Service |
| 🔹 minor | security-2 | security | S7 | `src/auth/login.py:57` | Login-Fehlversuche werden nicht protokolliert |

<details><summary>Belege und Empfehlungen</summary>

**quality-1** – AK-4 (abgelaufenes Token) ohne Testfall
- Beleg: 4-tests.md enthält keinen Testfall für AK-4; im Code existiert keiner
- Empfehlung: Testfall im Testplan ergänzen, dann umsetzen

**security-1** – Admin-Export ohne Rollenprüfung
- Beleg: /admin/export prüft nur gültiges Token, nicht die Rolle admin
- Empfehlung: Rollenprüfung serverseitig ergänzen

**architecture-1** – Kein Timeout für Aufruf Auth-Service
- Beleg: requests.get ohne timeout-Parameter
- Empfehlung: Timeout und Retry mit Backoff ergänzen

**security-2** – Login-Fehlversuche werden nicht protokolliert
- Beleg: Kein Log-Eintrag im except-Zweig
- Empfehlung: Sicherheitsereignis ohne personenbezogene Daten loggen

</details>

## Zurück an die Planung

Diese Befunde haben ihre Ursache im Plan. Erst den Plan korrigieren, dann den Code.

- **Ebene 4 · Tests:** quality-1 (AK-4 (abgelaufenes Token) ohne Testfall)

## Offene Fragen (Refinement)

**F-7** (architektur, Runde 2) 🛑 kritisch: Wie lange sind Tokens gültig und wo werden sie widerrufen?
- A: 15 min + Refresh-Token, Widerruf über Sperrliste im Auth-Service
- B: 8 h ohne Refresh, Widerruf nur durch Schlüsselrotation

## Akzeptierte Risiken

- **security-1** (major): Endpunkt hinter VPN, Rollenprüfung folgt mit TASK-14 im nächsten Sprint – akzeptiert von Max Mustermann, gültig bis 2027-01-15

## Prüfumfang je Reviewer

Auch ein grünes Ergebnis muss begründen, was geprüft wurde.

**architecture** (codex):
- A1: Änderung gegen 2-architektur.md und ADR-0004 (Auth-Service) abgeglichen
- A2: Importe in src/** auf Schichtenrichtung geprüft
- A6: Container-Diagramm mit Modulabhängigkeiten verglichen

**quality** (codex):
- Q1: AK-1 bis AK-4 gegen Tests in tests/api/
- Q2: Testdateien mit Testplan 4-tests.md verglichen
- Q3: Fehlerfälle für abgelaufene Tokens gesucht

**security** (codex):
- S1: alle neuen Endpunkte in src/api/routes.py auf Token-Prüfung
- S6: Trust Boundary Web-App/Auth-Service im Datenflussdiagramm
- Scanner-Bericht (semgrep, gitleaks, osv) ausgewertet

## Deine Freigabe

1. Kurz selbst in den Code-Diff schauen, **bevor** du die Befunde liest.
2. Schaubilder und Befunde oben prüfen.
3. Pull Request mit **Approve** freigeben. Der Kommentar braucht eine Zeile `Geprüft: …` mit dem, was du geprüft hast. Ohne diese Zeile zählt die Freigabe nicht.

<details><summary>Code-Diff (Übersicht)</summary>

```
 docs/plan/2-architektur.md
 docs/plan/offene-fragen.yaml
```

</details>
