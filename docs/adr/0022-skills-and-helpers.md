# ADR-0022 · Skills coordinate work and optional helpers perform individual steps

```mermaid
flowchart TD
  user[Request in the matching app] --> skill[Factory skill]
  skill --> local[Optional helper for a single step]
  local --> check{Valid context, permissions and evidence?}
  check -->|No or unclear| stop[Stop]
  check -->|Yes| action[Perform one action and save its result]
  action -->|Filtered result after approval| skill
  skill -->|Approved context| role[Separate session per role]
  role -->|Result for validation| local
  skill --> done[Completion or pending decision]
```

[ADR-0023](0023-skills-only.md) defers the helper design. The first release
runs entirely in the app. This record preserves the decisions for a possible
later extension.

## Product boundary

[LF-32](../plan/offene-fragen.yaml) limits the product to skills and supporting
resources for Codex and Claude Code. No standalone application, public CLI,
API, broker process, database, scheduler or installation in a target repository.

The entry skill manages the conversation, selects the next authorized action,
hands off to independent roles and presents decisions. The app supplies
sessions and native permissions. If an independent read-only session is
unavailable, the review stays pending. Implementation uses a separate session.

Each proposed helper has a single purpose, such as reserving a checkout,
checking evidence or executing a confirmed push. It verifies prerequisites,
holds the relevant locks until the result is durable and exits. Helpers can
share validation functions. They never start the next phase or wait for work.
Git and GitHub access and role invocation remain app tools.

Across calls, rely only on protected local records, durable reservations
and freshly verified state. Reacquire locks before acting. Verify, consume
and apply a one-time grant within the same protected step. If a local
confirmation or binding cannot be verified, skip the action.

## LF-33 A · Native evidence for future helpers

Each helper would verify the app and session locally. For protected actions,
the app must also demonstrate specific consent under LF-30 and LF-31.
General tool permissions are insufficient. No fallback dialog. P11 must
demonstrate feasibility separately for each app.

## Effect on earlier decisions

| Previous decision | Effect of LF-32 |
|---|---|
| LF-4, ADR-0006 | Start exclusively through skills. |
| LF-11, LF-12, LF-18, ADR-0010 | Remove service controls and system notifications. |
| LF-9, LF-10, LF-15, LF-20 | Clean up and rework only on request. Resume only matching runs. Replace polling with a 24-hour reminder threshold. |
| LF-21, LF-27 through LF-31 | Keep profile filtering, protected storage and approvals. Drop the CLI protocol, combined detail view and service journal. |

## LF-34 A · On-demand PR maintenance

Each explicit maintenance request checks all tracked Factory PRs in the
active profile once. Handle comments, due reminders and safe cleanup after
verified merges. Existing authorization rules still apply. The Factory does
nothing between requests. Read-only status requests cannot trigger rework
or cleanup.
