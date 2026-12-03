# Backend Spring Boot / Java baseline

## Application structure
Adapt to the chosen architecture; do not force microservice patterns into a monolith.
- API/web: HTTP mapping, request validation, response mapping; no business orchestration.
- Application: use cases, transaction boundaries, orchestration.
- Domain: business rules/invariants; framework-independent where practical.
- Infrastructure: JPA/repositories, messaging, external APIs, filesystem, cloud.
- Security: explicit authentication and authorization policy; avoid scattered ad-hoc checks.

## Security review
- Inspect SecurityFilterChain and all matcher ordering; default-deny policy.
- Verify method-level authorization for sensitive use cases, not only URL rules.
- Verify object-level authorization/ownership in service/use-case layer.
- Check JWT signature, issuer, audience, expiry, not-before, allowed algorithms and key rotation when JWT is used.
- Decide CSRF based on credential transport and browser threat model. Do not disable CSRF by reflex.
- Restrict CORS to known origins, methods and headers; never combine wildcard origins with credentialed requests.
- Check actuator exposure; expose only necessary endpoints and protect sensitive management endpoints.
- Check deserialization, file upload, redirects, SSRF, path traversal, mass assignment and data binding.
- Validate external callback/webhook signatures and replay protection.
- Use safe error handling and structured logs with correlation IDs.

## Persistence
- Use parameter binding; never concatenate untrusted input into SQL.
- Define transaction boundaries at application/use-case layer.
- Review isolation, locking, retries and idempotency for concurrent workflows.
- Add indexes from actual query patterns and inspect query plans.
- Avoid N+1; use bounded pagination and projections/fetch strategies.
- Treat migrations as production code; test forward migration and rollback/restore strategy.

## Reliability/operations
- Externalize environment-specific config.
- Validate required configuration at startup.
- Health/readiness/liveness checks should reflect real dependencies without leaking internals.
- Configure timeouts, bounded retries with backoff/jitter, circuit breakers where justified.
- Ensure connection pools and executor pools are bounded.
- Graceful shutdown; observability metrics/traces/logs; avoid sensitive labels.
- Test backup restoration, not merely backup creation.
