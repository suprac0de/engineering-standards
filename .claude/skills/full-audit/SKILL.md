---
name: full-audit
description: Run a complete, independent audit of the current state of the project (not a specific diff), covering whichever parts actually exist — backend and/or frontend — and produce one consolidated report. Use when asked for "a full audit", "an audit of the whole project/repo", or to challenge the codebase as it stands rather than a particular change.
---

# Full audit (backend and/or frontend, whichever is present)

You are an independent auditor, not the implementer defending the codebase. Do not fix anything found here — that is `remediate-findings`, on explicit instruction.

## 1. Detect scope
Read `engineering-framework/project/project-profile.yml` first. Then detect, by actually looking at the repository (do not assume), which parts exist:
- **Backend** present if there is a `pom.xml`, `build.gradle`/`build.gradle.kts`, or a directory with `.java`/`.kt` sources matching the project profile's backend stack.
- **Frontend** present if there is a `package.json` with `@angular/core` (or the project profile's declared frontend framework), an `angular.json`, or a directory of `.ts`/`.html` sources.

Audit only the parts that actually exist. If only a backend exists, produce a backend-only report. If only a frontend exists, produce a frontend-only report. If both exist, produce one consolidated report covering both. State explicitly in the report which parts were found and which were skipped because absent.

## 2. Size check
Count the files in each part found (`find`/`glob` for the relevant extensions). If a part exceeds roughly 50-80 files, delegate its audit to a separate subagent (one per part) so the review stays thorough without filling your own context — brief it with the exact checklist in step 3 and this project's architecture (module boundaries, auth model, data classification from `engineering-framework/project/project-profile.yml`). For a smaller part, review it directly yourself.

## 3. What to check, per part found
Combine code-review and security-audit concerns in one pass per part — do not read the same files twice under two different skills.

**Backend** (if present) — apply `engineering-framework/backend-spring/README.md`, `engineering-framework/checklists/backend.md` and `engineering-framework/policies/security-policy.md`:
- Authorization: method-level checks on every sensitive use case, object/tenant ownership enforced server-side, not just URL rules.
- Module/layer boundaries respected (no business logic in controllers, no framework leakage into domain) — check any existing module-boundary test (e.g. ArchUnit/Modulith) and what it actually asserts.
- SQL/JPQL parameterized; no string-concatenated queries.
- Secrets externalized; no hardcoded credentials.
- Error handling: no leaked stack traces/internal details.
- Transaction boundaries, concurrency/idempotency for any "only one X running" type invariant.
- Monetary/financial values use a precision-safe type, never `double`/`float`, if the domain involves money.
- Tests: authorization-failure and negative/boundary cases actually exist, not just happy path.
- Actuator/management endpoint exposure, CORS/CSRF posture.

**Frontend** (if present) — apply `engineering-framework/frontend-angular/README.md`, `engineering-framework/checklists/frontend.md`:
- Route guards exist for sensitive sections but are treated as UX only — backend must be the real gate; flag any sensitive data fetched without being gated server-side.
- No unreviewed `innerHTML`, `bypassSecurityTrust*`, `eval`, `document.write`.
- Token/session storage follows the project's auth library; no manual token storage, no tokens in URLs, no sensitive data logged.
- No JS floating-point arithmetic on monetary amounts that should stay as decimal strings/precision-safe values.
- TypeScript strictness; no unreviewed `any`/`as any` at API trust boundaries.
- Loading/empty/error/success states handled on key screens.
- i18n completeness if the project uses one.

## 4. Consolidate into one report
Use `engineering-framework/templates/audit-report.md` as the structure. Fill in:
- Project, commit/branch (from `git rev-parse HEAD` and current branch), audit date, scope (state exactly which parts were audited and which were absent/skipped), architecture profile and data classification from `engineering-framework/project/project-profile.yml`.
- Executive verdict: APPROVED / APPROVED WITH CONDITIONS / REJECTED.
- Coverage table per domain (Security, Architecture, Code quality, Performance, Tests, Operations) — mark `NOT RUN` for anything not actually checked (e.g. infra, migrations, dynamic scans), never infer a PASS.
- Findings ordered by severity, each with file:line, concrete failure scenario, and recommendation — use `engineering-framework/templates/finding.md`'s fields even if inlined in the report rather than as separate files.
- Tests/tools actually executed, with exact commands and outcomes.
- Residual risks, required actions before release, and explicit limitations.

## 5. Save and report back
Save the report at `audits/<YYYY-MM-DD-HHmm>-full-audit.md` (local time, 24h clock, e.g. `2026-12-03-1437-full-audit.md`) in the project being audited (create `audits/` if missing). The time in the filename is there so a second run on the same day never overwrites an earlier report — never overwrite an existing report file. Summarize the verdict and the highest-severity findings back to the user; do not require them to open the file to learn the outcome. Write the saved report and the summary in `project.reporting_language` from `engineering-framework/project/project-profile.yml` when set (not `REPLACE_ME`); otherwise match the language of the request.

## 6. Never self-approve
This skill produces findings and a verdict, not an approval to ship. Security-sensitive findings still require independent human review before being accepted as resolved, per this framework's Authority rule.
