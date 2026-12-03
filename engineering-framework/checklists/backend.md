# Backend Spring Boot checklist

- [ ] Spring Boot/Security versions and support status recorded.
- [ ] SecurityFilterChain reviewed; deny-by-default; matcher order understood.
- [ ] Sensitive methods/use cases protected with appropriate authorization.
- [ ] Object ownership and tenant isolation enforced server-side.
- [ ] Authentication/token validation and key rotation reviewed.
- [ ] CSRF decision documented for actual credential transport.
- [ ] CORS allowlist minimal; credentials policy safe.
- [ ] Request DTO validation and domain invariants enforced.
- [ ] SQL/JPQL parameterized; no unsafe dynamic query construction.
- [ ] File upload, SSRF, redirects, deserialization and path traversal considered.
- [ ] Actuator/management endpoints minimized and protected.
- [ ] Error responses do not leak internals.
- [ ] Logs redact secrets and sensitive data.
- [ ] Timeouts, bounded retries, pool limits and graceful shutdown configured.
- [ ] DB indexes/query plans/N+1/pagination reviewed.
- [ ] Migrations tested; recovery/rollback approach documented.
- [ ] Unit/integration/security/API tests pass.
