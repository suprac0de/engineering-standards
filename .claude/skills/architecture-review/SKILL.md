---
name: architecture-review
description: Challenge a proposed or existing architecture, including modular monolith, microservices, layered, hexagonal and hybrid systems.
---

# Architecture review

1. Read project profile, requirements, constraints and existing ADRs.
2. Identify bounded contexts, modules/services, data ownership and deployment units.
3. Assess coupling/cohesion, dependency direction, transaction boundaries and API/event contracts.
4. For microservices, explicitly assess network failure, timeout/retry, idempotency, eventual consistency, observability and service identity.
5. For monoliths, assess module boundaries, package dependency rules and shared database coupling.
6. Evaluate security boundaries, data classification, availability, scalability, operability and cost.
7. Challenge complexity: explain why the selected style is justified versus simpler alternatives.
8. Produce an ADR draft for consequential decisions; do not make irreversible changes without approval.

Write the ADR and the review in `project.reporting_language` from `engineering-framework/project/project-profile.yml` when set (not `REPLACE_ME`); otherwise match the language of the request.
