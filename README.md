# Software Factory

Use Codex or Claude Code to take a GitHub change from a request through
planning, test design, implementation and three independent reviews.

## Start in your project

Open the target repository in the appropriate app. Once the skills are installed,
start a new chat and describe the change in your preferred language.

| App | Profile | Example |
|---|---|---|
| Codex | `itdesign` | `$software-factory Reject empty parser input and add a regression test.` |
| Claude Code | `themattcode` | `/software-factory Reject empty parser input and add a regression test.` |

Use `Status <run>` for a read-only summary, `Resume <run>` to continue or
`PR maintenance` for one pass over all tracked PRs in the active profile.
When independent delegation is unavailable or not authorized, use the
handoff in a fresh chat in the same app.

**Language policy.** Private conversation can be in any language. Write all
work products and publications in English, including code, tests, diagrams,
plans, reports, commits, issues and PR discussions. Preserve exact identifiers,
protocol values and quoted evidence where necessary.

The [entry skill](factory/skills/software-factory/SKILL.md) and six roles
use the app's existing tools and the project's checks. No Factory runtime,
additional API keys, scripts or target installation are required. Run
records default to `~/.software-factory/<profile>/`. See the
[operating limits](docs/adr/0023-skills-only.md) for permissions and concurrent work.

## Install the skills

Extract the seven folders in the appropriate archive directly into the
user's skill directory. Preserve unrelated skills and local edits.

| Archive | Destination |
|---|---|
| `.factory/skills/codex.zip` | `~/.agents/skills/` |
| `.factory/skills/claude.zip` | `~/.claude/skills/` |

The archives contain Markdown and the JSON review schema. Open a fresh
session if needed. Local Claude Code skills do not install automatically
in Claude.ai or Cowork.

## Develop the Factory

Install the Python dependencies in `factory/requirements.txt` and run
`make skills` to build both archives without installing them. Use
`make sync` after changing the shared roles or project rules. It regenerates
`AGENTS.md`, `CLAUDE.md`, `.agents/skills/` and `.claude/agents/`.

```mermaid
flowchart LR
  request[Request] --> plan[Five planning levels]
  plan --> refine{Questions resolved?}
  refine -->|No| options[Discuss options]
  options --> plan
  refine -->|Yes| planrev[Three plan reviews]
  planrev --> impl[Implementation]
  impl --> checks[Automated checks]
  checks --> rev[Three independent code reviews]
  rev --> dossier[Local review report]
  dossier --> human{Profile}
  human -->|themattcode| gate[Release gate]
  human -->|itdesign| approve[Human approval for the current head]
  approve --> gate
  gate --> operations[Operations]
  operations -.->|Feedback| plan
```

| Path | Purpose |
|---|---|
| `factory/profiles.yaml` | Profiles, risk rules and comparison tools |
| `factory/standards/` | Planning, diagrams and review criteria |
| `factory/roles/` | Shared role definitions and review output contract |
| `factory/schemas/` | Review result schema |
| `factory/scripts/` | Build tools, repository checks, reporting and deferred prototypes |
| `docs/plan/`, `docs/adr/` | Plans, decisions and historical designs |
| `docs/risikoakzeptanzen.yaml` | Explicitly accepted risks and rationale |

For the Factory repository itself, see [template setup](SETUP.md).

```bash
make setup
make check-plan
make test
make review BASE=main
make demo
```

Reviewers work independently of authors and receive neither PR descriptions
nor author history. Automated checks must pass before review. Missing or
invalid reviews block progress. Every verdict includes its scope. A timeout
can trigger a reminder but can never count as approval.

### Optional macOS sandbox probe

With the Codex CLI installed, run `python3 -B factory/tests/native_codex_probe.py`.
This synthetic probe uses temporary files and a temporary permission profile,
Git from `/Library/Developer/CommandLineTools/usr/bin/git` and a Perl loopback
client. It checks read access without filters or writes and verifies the local
listener before and after the network test. It changes no app settings and
does not authorize production access.
