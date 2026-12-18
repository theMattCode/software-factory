# Five planning levels

Work from top to bottom. Start each file in `docs/plan/` with the required
Mermaid diagram after its front matter. Refine incomplete levels before implementation.
Use English for all content, even when discussing decisions in another language.

| Level | File | Diagram | Definition of ready |
|---|---|---|---|
| 1 Scope | `1-ziel-scope.md` | C4 context | Name goals, non-goals and stakeholders. |
| 2 Architecture | `2-architektur.md` | C4 containers and data flows with trust boundaries | Describe components, interfaces and nonfunctional requirements. Record decisions in `docs/adr/`. |
| 3 Features | `3-features.md` | Sequence or state | Give each story acceptance criteria with IDs `AK-<n>`. |
| 4 Tests | `4-tests.md` | Coverage map from criteria to cases | Map every level 3 criterion to at least one test. |
| 5 Tasks | `5-tasks.md` | Dependency graph | Define small self-contained tasks referencing acceptance IDs. |

Use `status: entwurf` or `status: ready` in the front matter.

## Refinement

Document assumptions and questions in `docs/plan/offene-fragen.yaml`.
Offer two or three options with trade-offs and sketches where useful.
Never guess about security, data models or interfaces. Mark such questions
with `kritisch: true`. Record the user's decision in `entscheidung` and add
an ADR for architectural decisions. Increment `runde` on each new round.
After `max_rounds` (default three), propose deferral or a smaller scope.

Route each planning defect to its original level using `plan_level`.
Design tests before implementation in a separate test design session.
