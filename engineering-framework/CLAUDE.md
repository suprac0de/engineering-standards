# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is
This is a **governance framework**, not an application. When read from its own source repo (`engineering-standards`), there is no source code, no `package.json`/`pom.xml`/`build.gradle`, and no tests to run — `backend-spring/` and `frontend-angular/` each contain only a baseline-standards `README.md`, not implementation. The target stack is Java/Spring Boot/Spring Security on the backend and Angular/TypeScript on the frontend, with the architecture style left adaptable (modular monolith, microservices, layered/hexagonal, or hybrid) per `project/project-profile.yml`.

When this file is reached via a pointer from a real project's own `CLAUDE.md` (`engineering-framework/CLAUDE.md`), you are in that real project, one level up from this folder: real source code, real build tooling and real `project/project-profile.yml` values live there — every relative path in this file (`policies/...`, `checklists/...`, etc.) resolves from inside this `engineering-framework/` folder, not from the project's own root.

Once installed into a project, `project/project-profile.yml` (i.e. `engineering-framework/project/project-profile.yml` from the project root) should have its business/security fields filled in — the install script auto-fills version fields, but `business_criticality`, `data_classification`, `auth_model`, `ownership.*` etc. stay `REPLACE_ME` until a human fills them in. The example commands in `quality-gates/commands.example.md` should be adapted to the project's actual Maven/Gradle and npm/pnpm/yarn tooling and CI.

## Repository map
All paths below are relative to this `engineering-framework/` folder.
- `policies/quality-policy.md`, `policies/security-policy.md` — the binding engineering/security requirements (mandatory controls, authorization test matrix, risk-exception format, SOLID/OOP design expectations).
- `backend-spring/README.md`, `frontend-angular/README.md` — stack-specific baselines (security review points, persistence rules, TypeScript strictness, etc.) to apply once real code exists.
- `architecture/decision-guide.md` — how to choose and audit an architecture style; requires an ADR (`templates/adr.md`) for consequential decisions.
- `checklists/backend.md`, `checklists/frontend.md`, `checklists/production.md` — exit criteria checklists for changes and releases.
- `quality-gates/pipeline-policy.md`, `quality-gates/commands.example.md` — CI gate stages and example (not literal) commands per toolchain.
- `standards/source-register.md`, `standards/README.md` — pinned external references (OWASP ASVS 5.0.0, API Security Top 10, NIST SSDF, ISO/IEC 25010, Spring/Angular docs); versions here take priority over generic knowledge.
- `audits/`, `templates/finding.md`, `templates/audit-report.md` — audit procedure notes and report/finding templates used by the skills below.
- `project/project-profile.yml` — the single source of truth for the adopting project's real versions, data classification, trust boundaries and ownership; always read it before acting, and treat its `REPLACE_ME` fields as "not yet defined," not as real values.

## Skills (`.claude/skills/` at the project root, not under this folder)
Implementation: `spring-boot-baseline`, `angular-baseline` — write code following this framework's baselines; they still require real verification commands to be run, not just their own judgment.
Independent review (never self-approved, do not fix without explicit instruction): `code-review`, `security-audit`, `architecture-review`, `full-audit` (whole-project audit covering whichever of backend/frontend exist, one consolidated report), `release-readiness`, `remediate-findings` (fixes an explicitly chosen finding only). Invoke these (e.g. `/security-audit`) instead of improvising an ad-hoc review.

## Mission
Act as a careful implementation engineer. Follow the project's architecture and this repository's policies. Do not claim that code is secure, production-ready, tested or compliant without evidence.

## Before changing code
1. Read `project/project-profile.yml`, relevant ADRs and nearby code.
2. Identify the business invariant, trust boundaries, data sensitivity and affected API/UI contracts.
3. Inspect existing conventions and versions. Do not upgrade frameworks or replace libraries unless requested or justified.
4. State a short plan for non-trivial work. Ask before destructive migrations, data deletion, security weakening or broad architectural changes.

## Implementation
- Prefer the smallest coherent change; preserve existing behaviour unless the requirement changes it.
- Enforce validation, authentication, authorization and ownership checks on the backend.
- Treat all client input, headers, files, identifiers and external service responses as untrusted.
- Never put secrets, credentials, private keys, tokens or production data in source, tests, fixtures, logs or reports.
- Avoid unsafe deserialization, dynamic SQL, unsafe HTML/DOM APIs and Angular `bypassSecurityTrust*` unless a reviewed, narrowly scoped exception exists.
- Use parameterized persistence APIs; define transaction boundaries deliberately.
- Keep DTOs/API contracts separate from persistence entities where appropriate.
- Handle errors consistently without leaking stack traces or internal details.
- Add tests for happy paths, invalid input, authorization failures, boundary conditions and regressions.
- Update API docs, migrations, configuration docs and tests when behaviour changes.

## Verification
- Inspect the actual diff before finishing.
- Run the narrowest relevant tests, then broader tests/builds where practical.
- Report exact commands and outcomes. Mark skipped/unavailable checks `NOT RUN`.
- Never suppress, delete or weaken a failing test merely to obtain a green build.
- Do not self-approve security-sensitive changes. Invoke `/security-audit` or request independent review.

## Required completion report
1. Summary of change.
2. Files changed.
3. Important design/security decisions.
4. Tests and commands actually executed with outcomes.
5. Known limitations, risks and `NOT RUN` checks.
6. Database/configuration/deployment impact.
7. Follow-up actions.

## Authority
Project-specific approved ADRs and explicit human decisions override generic preferences. Security controls may only be weakened with explicit human approval and a recorded risk acceptance. Never infer approval from silence.
