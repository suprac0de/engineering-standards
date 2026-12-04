# Engineering quality policy

## Design
- Keep business rules in the domain/application layer, not controllers or Angular components.
- Maintain explicit module boundaries and dependency direction.
- Avoid circular dependencies and hidden cross-module database access.
- Use ADRs for consequential choices: auth, data ownership, persistence, messaging, caching, API versioning, deployment and architecture style.
- Prefer simple, observable designs over speculative abstraction.
- Apply SOLID and object-oriented design deliberately, not as ritual:
  - Single Responsibility: a class/service changes for one reason; split a class that mixes orchestration, business rules and I/O.
  - Open/Closed: prefer adding a new implementation (strategy, new class) over branching on type/enum inside existing logic.
  - Liskov Substitution: a subtype must honor its supertype's contract (preconditions, invariants, exceptions) — if substituting it changes correct caller behavior, the hierarchy is wrong.
  - Interface Segregation: keep interfaces/ports focused on what a given caller actually needs; do not force a client to depend on methods it never uses.
  - Dependency Inversion: depend on abstractions at architectural boundaries (ports between layers/modules), inject concrete implementations (Spring DI, Angular DI) — do not let domain/application code instantiate infrastructure directly.
  - Prefer composition over inheritance; use inheritance only for genuine is-a relationships with a stable contract, not to share code.
  - These are tools for the specific problem at hand, not a mandate to add interfaces/abstractions nobody needs yet (see "prefer simple designs" above).

## Maintainability
- Small cohesive classes/functions; clear names; explicit contracts.
- No dead code, unexplained TODOs, duplicated business rules or catch-and-ignore.
- Avoid generic `Object`, unchecked casts and TypeScript `any` except documented interop boundaries.
- Use consistent error model and structured logging.
- Document non-obvious business invariants and security assumptions.

## Testing
- Tests must be deterministic, isolated and meaningful.
- Test observable behaviour and failure cases, not private implementation details.
- Unit tests for domain rules; integration tests for persistence/security/configuration; API tests for contracts and authorization; E2E for critical user journeys.
- Coverage percentage is a signal, not proof. Define thresholds per risk and require tests for critical paths.
- No skipped/flaky tests without an issue, owner and expiry.

## Performance
- Define SLOs from business needs; do not invent universal latency thresholds.
- Measure before optimizing.
- Inspect query plans, indexes, N+1 queries, pagination, payload size, caching correctness, thread/connection pools and frontend bundle budgets.
- Load-test realistic workloads and data volumes for critical systems.
