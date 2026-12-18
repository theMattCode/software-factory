## Required review output

Return exactly one JSON code block matching `factory/schemas/review-result.schema.json`.
Write every free-text field in English. Preserve exact identifiers and paths.

```json
{
  "reviewer": "architecture",
  "stage": "plan",
  "verdict": "pass",
  "checked_scope": ["Compared module dependencies in the level 2 diagram with ADR-0004."],
  "findings": []
}
```

- Use the assigned reviewer and phase. Include what you examined and how.
  Empty scope invalidates the result, even for a pass.
- Each finding needs a unique role-prefixed ID, severity, rule ID, short
  title, evidence and `plan_level`. Add file, line and a recommendation
  where possible. Do not supply a patch.
- Use `blocker` for unacceptable release risk, `major` for required
  remediation or explicit disposition and `minor` for improvements.
  Any blocker or major requires `fail`. A pass can still have minor findings.
- Identify the planning level responsible for the defect or use `code`.
  Never invent findings. Document uncertainty in the evidence and classify
  uncertain findings no higher than minor.
