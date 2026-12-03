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
6. Inspect tests for meaningful assertions and negative cases.
7. Run relevant available checks; record exact commands and outcomes.
8. Report actionable findings with file/line and severity.
9. Separate defects from style preferences.
10. Do not silently fix findings. Ask or wait for explicit remediation instruction.

Output: summary, findings, tests run, checks not run, recommendation.
