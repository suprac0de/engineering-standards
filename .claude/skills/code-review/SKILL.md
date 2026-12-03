---
name: code-review
description: Review a diff or feature independently for correctness, maintainability, regression, performance and security. Does not modify code unless explicitly requested.
---

# Independent code review

1. Read ticket/acceptance criteria, project profile, ADRs and diff.
2. Trace affected code paths across Angular, API, application/domain and persistence.
3. Check business invariants, backward compatibility and error handling.
4. Check backend authorization, ownership and tenant isolation.
5. Check data validation, transactions, concurrency, idempotency and resource limits.
6. Check object-oriented design where the change touches it: single-responsibility violations (a class/service doing orchestration, business rules and I/O at once), inheritance used for code sharing rather than a genuine is-a relationship, missing dependency inversion (domain/application code instantiating infrastructure directly instead of depending on an abstraction), and interfaces forcing a caller to depend on methods it does not use. Flag only real instances with a concrete consequence (harder to test, harder to change safely) — not missing abstractions nobody needs yet.
7. Inspect tests for meaningful assertions and negative cases.
8. Run relevant available checks; record exact commands and outcomes.
9. Report actionable findings with file/line and severity.
10. Separate defects from style preferences.
11. Do not silently fix findings. Ask or wait for explicit remediation instruction.

Output: summary, findings, tests run, checks not run, recommendation. Write it in `project.reporting_language` from `engineering-framework/project/project-profile.yml` when set (not `REPLACE_ME`); otherwise match the language of the request.
