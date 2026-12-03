---
name: remediate-findings
description: Fix explicitly selected audit findings while preserving scope, adding regression tests and proving the correction.
---

# Remediate audit findings

1. Read the finding and confirm its scope and acceptance criteria.
2. Reproduce the issue safely where possible.
3. Explain the planned minimal correction before broad or risky changes.
4. Implement the fix without weakening security controls or deleting tests.
5. Add regression tests covering the exploit/failure scenario and adjacent boundaries.
6. Run focused tests, then relevant broader checks.
7. Inspect the final diff and verify no unrelated changes.
8. Update the finding with evidence, commands and residual risk.
9. Mark as fixed only after successful verification; otherwise state what remains.

Write the finding update and summary in `project.reporting_language` from `engineering-framework/project/project-profile.yml` when set (not `REPLACE_ME`); otherwise match the language of the request.
