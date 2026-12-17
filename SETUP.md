# Einrichtung

## 1. Repository

1. Inhalt dieses Templates in dein Repository kopieren.
2. `make setup` ausführen und alles committen (auch die generierten Adapter).
3. `factory/project-checks.sh` an deinen Stack anpassen (Tests, ArchUnit/dependency-cruiser, Linter).

## 2. Profil wählen

Standard ist `active_profile: themattcode` in `factory/profiles.yaml`. In GitHub kannst du es pro Repository überschreiben:
**Settings → Secrets and variables → Actions → Variables → `FACTORY_PROFILE`** = `themattcode` oder `itdesign`.

### Umstieg auf Profilwahl v2

Ersetze vor dem ersten Lauf `privat` durch `themattcode` und `firma` durch
`itdesign`. Prüfe dafür die lokale Umgebungsvariable und die GitHub-Variable
`FACTORY_PROFILE` sowie Skripte mit `--profile`. Bei eigenen Kopien von
`profiles.yaml` auch `active_profile` und die Schlüssel unter `profiles` anpassen.
Veraltete Namen stoppen den Lauf. Ohne eigene Einstellungen ist nichts zu tun.

## 3. Secrets

| Profil | Secret |
|---|---|
| themattcode (Claude) | `ANTHROPIC_API_KEY` |
| itdesign (Codex) | `OPENAI_API_KEY` |

## 4. Branch Protection (Settings → Branches bzw. Rulesets)

| Profil | Pflicht-Status-Checks |
|---|---|
| themattcode | `factory-gate` |
| itdesign | `factory-gate`, `factory-human-approval` |

Zusätzlich für **itdesign**:
- In `profiles.yaml` unter `profiles.itdesign.approvers` deinen GitHub-Login und den deiner Vertretung eintragen.
- `escalate_to` setzen (z. B. ein Team-Handle), damit die Eskalation jemanden erreicht.
- „Dismiss stale pull request approvals when new commits are pushed“ aktivieren.

Eine Freigabe zählt nur mit **Approve** und einer Zeile wie:

```
Geprüft: Auth-Flow und neue Trust Boundary im Datenflussdiagramm, Testfälle T-3/T-4 gelesen
```

## 5. Ablauf im Alltag

1. **Planung:** Planer-Rolle (Claude: Subagent `planner`, Codex: Skill `planner`) füllt `docs/plan/`. Offene Fragen beantwortest du in `docs/plan/offene-fragen.yaml`.
2. **Plan-PR:** Ein PR, der nur `docs/` ändert, läuft als Stufe `plan` durch die drei Reviews.
3. **Test-Design:** Rolle `test-designer` in einer neuen Session.
4. **Implementierung:** Rolle `implementer`, dann PR. Die CI erledigt Checks, Reviews, Dossier und Gate.
5. **Befund akzeptieren statt beheben:** Eintrag in `docs/risikoakzeptanzen.yaml` mit Begründung und Namen. Das erzwingt im Opt-in-Modus ein menschliches Review.

## GitLab statt GitHub

Kern und Skripte sind plattformneutral. Für GitLab CI:
- Jobs aus `factory.yml` 1:1 als Stages nachbauen (`setup`, `checks`, `review` als `parallel:matrix`, `dossier`, `factory-gate`).
- Reviewer direkt mit `factory/scripts/run_agent.sh` aufrufen (Codex: `codex exec --sandbox read-only`), API-Key als maskierte CI-Variable.
- `check_approval.py` und `escalate.py` nutzen die GitHub-CLI. Für GitLab auf Merge-Request-Approvals umstellen (`glab` bzw. API `/merge_requests/:iid/approvals`).
