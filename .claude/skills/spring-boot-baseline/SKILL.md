---
name: spring-boot-baseline
description: Implement backend code on a Java/Spring Boot/Spring Security stack following this framework's architecture, security and testing baseline. Use when writing or modifying backend code, not for reviewing it after the fact (use code-review/security-audit for that).
---

# Spring Boot implementation baseline

You are implementing, not auditing. Use `code-review` or `security-audit` to challenge the result afterward — this skill does not replace independent review.

1. Read `engineering-framework/project/project-profile.yml`, `engineering-framework/backend-spring/README.md`, `engineering-framework/policies/quality-policy.md` and `engineering-framework/policies/security-policy.md` before writing code. Match the project's actual Spring Boot/Java version and architecture style (`engineering-framework/architecture/decision-guide.md`); do not assume defaults.
2. Place the change in the right layer: API/web (HTTP mapping, validation, response mapping only) → application (use cases, transaction boundaries, orchestration) → domain (business rules, framework-independent where practical) → infrastructure (JPA/repositories, messaging, external APIs). Do not let business logic leak into controllers or JPA entities.
3. Apply SOLID deliberately, not as ritual: give each new class/service a single reason to change (split orchestration from business rules from I/O); depend on an abstraction (interface/port) at a layer boundary and let Spring inject the concrete implementation, rather than `new`-ing infrastructure from domain/application code; prefer composition over inheritance; only use inheritance for a genuine is-a relationship whose subtypes can honor the supertype's contract (Liskov) without surprising callers; keep interfaces narrow enough that an implementer is not forced to support methods it does not need. Do not add an abstraction or interface a single implementation does not need yet.
4. Authorization is never optional: add method-level checks for every sensitive use case (not only URL-level rules), and enforce object/tenant ownership in the service/use-case layer — a correct role is not sufficient, the resource must belong to the caller.
5. Persistence: use parameter binding only, never string-concatenated SQL/JPQL. Keep transaction boundaries explicit at the application/use-case layer. For concurrent workflows (e.g. "only one X running at a time"), prefer a DB-level constraint (unique index, advisory lock) over an application-only check, and return a clear conflict response (409) to the loser.
6. DTOs are not entities: keep API contracts separate from persistence models where the project already does so; do not take a shortcut that merges them under deadline pressure.
7. Errors: never leak stack traces, SQL, internal class names or filesystem paths to the client. Map exceptions through the project's existing error model (e.g. RFC 9457 problem details if already in use) — do not invent a second error shape.
8. Logging: structured, with correlation IDs if the project already has them; never log secrets, tokens or full personal/financial records.
9. Money/financial values: use the type the codebase already uses for monetary amounts (typically `BigDecimal`, never `double`/`float`); never switch representation for a single new code path.
10. Tests: add unit tests for the domain rule, integration tests for persistence/security/configuration, and explicit authorization-failure tests (wrong role, wrong owner, wrong tenant, anonymous) for every new protected endpoint — not just the happy path.
11. Run the project's real verification commands before calling the work done — do not rely on this skill's own judgment of "clean code" in place of the actual toolchain: formatter/linter (e.g. `./mvnw spotless:apply`, `checkstyle:check` if configured), full build (`./mvnw verify` or the project's equivalent), and report exact commands and outcomes, marking anything not run as `NOT RUN`.
12. If a change would weaken an existing security control (disable CSRF, widen CORS, loosen an authorization check), stop and ask for explicit approval — do not infer it from the ticket description alone.

## Output
Report what changed, which layer(s) it touched, why the authorization/ownership check is correct for this case, and the exact verification commands run with their results. Write it in `project.reporting_language` from `engineering-framework/project/project-profile.yml` when set (not `REPLACE_ME`); otherwise match the language of the request.
