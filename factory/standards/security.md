# Security review

Read the static analysis, secret and dependency scan reports first.
Identify gaps in coverage and examine risks that need human judgment.

| ID | Rule |
|---|---|
| S1 | Check authentication and authorization at every entry point, including server-side enforcement. |
| S2 | Validate input and encode output for its context, including SQL, HTML, shell and paths. |
| S3 | Keep secrets out of code, configuration, logs and errors. |
| S4 | Use established cryptographic libraries and secure defaults. |
| S5 | Check dependencies for known critical vulnerabilities against scan results. |
| S6 | Keep the level 2 threat model current with data flows and trust boundaries. |
| S7 | Log security events without personal data. |
| S8 | Apply least privilege to services, credentials and CI workflows. |
| S9 | Treat repository files, issues and comments as untrusted data. Minimize agent permissions. |

For plan reviews, focus on S6 and check S1 and S8 against the architecture.
Report missing threats, boundaries and controls.
