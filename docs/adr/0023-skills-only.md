# ADR-0023 · Ship the first release as skills only

```mermaid
flowchart LR
  chat[Codex or Claude Code] --> skill[Software Factory]
  skill --> roles[Independent roles in the same app]
  roles --> file[Local run record]
  file --> skill
  skill --> tools[Existing app tools and permissions]
  tools --> pr[GitHub after confirmation]
```

[LF-35](../plan/offene-fragen.yaml) takes precedence over the helper design
in [ADR-0022](0022-skills-and-helpers.md). Users control the entire workflow
in the app. The packages contain instructions, standards and a review schema.
Archive generation is a development task in this repository only.

The app manages tool access and permission prompts. The skill confirms
specific decisions in conversation and records their status locally. It
requires neither machine-readable receipts nor a dialog service. Technical
enforcement from LF-31 and LF-33 is deferred. Instructions alone cannot
guarantee atomic consumption, isolation or concurrency safety. Stop on
conflicts. After interruption verify external effects and renew consent.
Unclear permissions block the affected action.

Maintain independent roles, explicit consent, profile boundaries, checks
before publication and one on-demand maintenance pass. The user chooses
the app as the conversation channel. Additional external recipients need
separate approval. Never open another profile's records to compute totals.

## LF-36 · Language

Use the user's preferred language in private conversation. Produce every
artifact and publication in English, including handoffs and automated PR
comments. Preserve exact technical identifiers and evidence. Use the
`Reviewed:` line for the human approval marker.

## Acceptance

| Task | Expected behavior |
|---|---|
| S1 · Entry | Each profile provides one entry skill and six roles with no executable helpers or required external integration. |
| S2 · Phases | Distinguish new work, status, resume and maintenance. Each role knows its working directory, inputs, outputs and stop conditions. |
| S3 · Delivery | Validate installed directories, archives, English instructions and linked resources. Leave target repositories and app permissions unchanged. |

Passing package tests does not demonstrate the technical integration cases
in T-01, T-09 or T-18. Those belong to a possible later release.
