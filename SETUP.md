# Einrichtung

## 1. Repository

1. Inhalt dieses Templates in dein Repository kopieren.
2. `make setup` ausführen und alles committen (auch die generierten Adapter).
3. `factory/project-checks.sh` an deinen Stack anpassen (Tests, ArchUnit/dependency-cruiser, Linter).

## 2. Profil wählen

Standard ist `active_profile: privat` in `factory/profiles.yaml`. In GitHub kannst du es pro Repository überschreiben:
**Settings → Secrets and variables → Actions → Variables → `FACTORY_PROFILE`** = `privat` oder `firma`.

## 3. Secrets

| Profil | Secret |
|---|---|
| privat (Claude) | `ANTHROPIC_API_KEY` |
| firma (Codex) | `OPENAI_API_KEY` |

## 4. Branch Protection (Settings → Branches bzw. Rulesets)

| Profil | Pflicht-Status-Checks |
|---|---|
| privat | `factory-gate` |
| firma | `factory-gate`, `factory-human-approval` |

Zusätzlich für **firma**:
- In `profiles.yaml` unter `firma.approvers` deinen GitHub-Login und den deiner Vertretung eintragen.
- `escalate_to` setzen (z. B. ein Team-Handle), damit die Eskalation jemanden erreicht.
- „Dismiss stale pull request approvals when new commits are pushed“ aktivieren.

Eine Freigabe zählt nur mit **Approve** und einer Zeile wie:

```
Geprüft: Auth-Flow und neue Trust Boundary im Datenflussdiagramm, Testfälle T-3/T-4 gelesen
```

## 5. Dossier-Kommentar auf GitHub aktivieren

Übernimm `.github/workflows/factory.yml`, `.github/workflows/factory-publish.yml`
und die Factory-Skripte gemeinsam auf den Standardbranch. Erst dann startet
GitHub den Folgelauf für abgeschlossene `factory`-Läufe. Der Publisher benötigt
für das automatisch bereitgestellte Job-Token `actions: read`, `contents: read`
und `pull-requests: write`. Ein zusätzliches Secret ist unnötig.

Öffne zum Prüfen einen internen PR und pushe danach einen weiteren Commit.
Prüfe in **Actions → factory-publish**, ob auf den ersten POST ein PATCH mit
derselben Kommentar-ID folgt. Auch bei rotem Gate kann ein Dossier erscheinen.
Der Kommentar zeigt ungeprüften PR-Text als Codeblock und hat keine Freigabewirkung.
Das formatierte Dossier und den vollständigen Checkbericht findest du in den
Artefakten `dossier` und `checks` des ursprünglichen Laufs.

Der Folgelauf hat einen eigenen Status. Bei fehlender eindeutiger PR-Zuordnung,
Forks, veraltetem Head oder fehlendem Kommentarartefakt bricht er ab.
Bei mehreren Dossier-Kommentaren von `github-actions[bot]` mit der ersten Zeile
`<!-- factory-dossier -->` bereinige die Duplikate vor einem erneuten Lauf.
Ältere Kommentare ohne Marker bleiben erhalten. Pro PR können bis zu 100
Veröffentlichungen warten. Falls GitHub einen Lauf wegen voller Warteschlange
verwirft, starte die Veröffentlichung für den aktuellen Stand erneut.

## 6. Ablauf im Alltag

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
