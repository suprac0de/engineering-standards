# Architecture selection and audit guide

The framework is architecture-neutral. Select a profile per project and document why.

## Modular monolith
Use when a single deployable unit is appropriate and module boundaries can be enforced.
Audit: module ownership, package dependency rules, no cross-module repository leakage, transaction boundaries, independent module tests, migration coordination, deployment blast radius.

## Microservices
Use only when independent deployment/scaling/ownership justify distributed-systems costs.
Audit: service ownership, API/event contracts, identity propagation, service-to-service authentication, authorization at each service, timeouts, retries, idempotency, tracing, schema evolution, saga/compensation, eventual consistency, message poison handling, secrets and network policies.

## Layered / hexagonal
Audit: inward dependency direction, domain isolation, ports/adapters, framework leakage, testability, transaction placement and mapping boundaries.

## Hybrid
Name each bounded context and explain why its architectural style differs. Do not allow accidental architecture.

## Required Architecture Decision Record (ADR)
For every consequential decision record: context, options, decision, rationale, consequences, security implications, operational implications, rejected alternatives, owner, date and review trigger.
