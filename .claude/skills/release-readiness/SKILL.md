---
name: release-readiness
description: Evaluate whether a specific commit/build is ready for production using release evidence, security gates, test results and operational readiness.
---

# Release readiness

1. Identify exact commit, artifact, environment and release scope.
2. Read production checklist and project profile.
3. Inspect CI results and run missing safe checks where possible.
4. Verify unresolved findings and signed risk exceptions.
5. Verify migrations, backup/restore, rollback, monitoring, alerting, runbooks and SLO evidence.
6. Check production configuration, secrets, TLS, CORS, CSP and management endpoints.
7. Never infer success from a green badge without inspecting the evidence.
8. Return GO / GO WITH CONDITIONS / NO-GO with blockers and evidence.
9. Do not deploy or change production unless explicitly authorized.

Write the verdict and evidence summary in `project.reporting_language` from `engineering-framework/project/project-profile.yml` when set (not `REPLACE_ME`); otherwise match the language of the request.
