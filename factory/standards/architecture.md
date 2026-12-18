# Architecture review

Cite a rule ID for each finding.

| ID | Rule |
|---|---|
| A1 | Match the approved level 2 plan and current ADRs. Report deviations that lack a new ADR. |
| A2 | Dependencies follow the permitted direction between layers and modules. Reject cycles. |
| A3 | Version public interfaces. Justify breaking changes in the plan. |
| A4 | Require an ADR for new runtime dependencies, databases or services. |
| A5 | Address level 2 requirements for performance, scaling, operations and observability. |
| A6 | Compare diagrams with actual code and report drift. |
| A7 | Keep related behavior together and coupling low. Keep business logic out of controllers. |
| A8 | Check error handling, timeouts, retries and idempotency at system boundaries. |

During plan review, compare A1–A5 with levels 1 and 2 and the ADRs.
Assess feasibility, completeness and rationale.
