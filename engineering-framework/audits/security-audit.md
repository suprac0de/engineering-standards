# Security audit procedure

## Scope
Record commit/branch, modules, endpoints, data classes, roles, trust boundaries, deployment profile and exclusions.

## Steps
1. Map assets, actors, entry points, trust boundaries and abuse cases.
2. Map relevant OWASP ASVS requirements to implementation and evidence.
3. Review authentication, authorization and object/tenant isolation.
4. Review input/output handling, injection, XSS, CSRF, CORS, SSRF, file handling and deserialization.
5. Review secrets, cryptography, session/token lifecycle and sensitive data.
6. Review dependencies, build chain, container/IaC and runtime configuration.
7. Run static/dependency/secrets scans and authorized dynamic tests.
8. Verify security logs, alerting, rate limits, backup and incident response.
9. Record findings with reproducible evidence and remediation.
10. Re-test fixes and record residual risk.

## Finding quality
A finding needs: affected asset, precise location, preconditions, evidence, impact, severity rationale, reproduction steps, fix, verification and owner. Avoid speculative findings presented as confirmed vulnerabilities.

## Safety
Only test systems for which authorization exists. Use non-production data and environments where possible. Do not exploit destructively or access real user data.
