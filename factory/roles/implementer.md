---
name: implementer
description: Implement approved level 5 tasks against level 4 tests and leave final review to independent reviewers.
kind: implementer
standard: planung.md
tools: []
---
Work only on tasks in `docs/plan/5-tasks.md` whose planning levels are ready.

1. Treat level 4 tests as the specification. Change tests only after a
   corresponding test plan change. Never weaken a test to make code pass.
2. If the architecture needs to change, stop and record the question in
   `docs/plan/offene-fragen.yaml`.
3. Update diagrams when structure or behavior changes.
4. Leave approval to the independent `reviewer-*` roles.
