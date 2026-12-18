# Repository template setup

For the current skills, follow [Install the skills](README.md#install-the-skills).
The instructions below apply only to repositories maintaining the legacy template.

## Repository

Copy the template into the repository, run `make setup`, commit the generated
adapters and adjust `factory/project-checks.sh` to run the project's tests,
architecture checks and linters.

## Profiles and secrets

The default profile in `factory/profiles.yaml` is `themattcode`.
To override it, set the GitHub Actions repository variable `FACTORY_PROFILE`.

| Profile | CI secret | Required branch checks |
|---|---|---|
| themattcode | `ANTHROPIC_API_KEY` | `factory-gate` |
| itdesign | `OPENAI_API_KEY` | `factory-gate`, `factory-human-approval` |

For profile version 2, replace the legacy values `privat` and `firma` with
`themattcode` and `itdesign` respectively. Check the local and GitHub variables,
`--profile`, `active_profile` and custom profile keys. Unknown names stop the run.

For `itdesign`, configure the GitHub logins of the reviewer and backup in
`profiles.itdesign.approvers`. Set `escalate_to` and enable dismissal of
stale approvals when a new commit is pushed. Submit **Approve** with a
separate line describing what you verified, for example:

```text
Reviewed: Checked the authentication flow, the new trust boundary and tests T-3 and T-4.
```

The English marker replaces the previous German marker. Existing approvals
using the old marker do not satisfy the updated check.

## Workflow

1. Use the planner to populate `docs/plan/`. Record the user's answers in
   `docs/plan/offene-fragen.yaml`. Use a separate test design session.
2. A PR limited to `docs/` triggers three plan reviews.
3. Use a separate implementation session. CI runs checks, reviews, reporting and gating.
4. To record a risk acceptance, include the rationale and responsible person in
   `docs/risikoakzeptanzen.yaml`. In opt-in mode this triggers human review.

## Porting the template to GitLab

The skills target GitHub. For a separate template port, map the setup, checks,
parallel reviews, report and gate jobs to GitLab stages. Use masked credentials
and read-only reviewer sessions via `factory/scripts/run_agent.sh`. Replace
GitHub calls in `check_approval.py` and `escalate.py` with the merge request
approval API or equivalent GitLab tools.
