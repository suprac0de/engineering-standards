# Security policy

## Mandatory controls
1. Server-side authorization for every protected operation, including object ownership and tenant boundaries.
2. Deny by default; least privilege; explicit public endpoints.
3. Validate input at trust boundaries; use allowlists and domain constraints.
4. Parameterized database access; no string-concatenated SQL/HQL.
5. Safe password hashing using a purpose-built password encoder; never reversible encryption for passwords.
6. Secrets externalized to an approved secret store or protected runtime injection.
7. TLS in transit; encryption at rest where required by data classification and threat model.
8. Secure cookies/session/token handling; explicit expiry, rotation/revocation strategy and CSRF design.
9. Security headers and restrictive, tested CORS/CSP policies.
10. Upload controls: authorization, size/type limits, content inspection where appropriate, non-executable storage and safe download headers.
11. No sensitive data, tokens, passwords or full personal records in logs.
12. Dependency, container and configuration scanning before release.
13. Audit events for security-relevant actions, with access protection and retention policy.
14. Error responses must not expose stack traces, secrets, SQL, filesystem paths or internal topology.
15. Rate limiting and abuse controls for authentication, expensive endpoints and sensitive workflows.

## Authorization test matrix
For each resource and operation, test:
- Anonymous caller.
- Authenticated caller without required role/authority.
- Correct role but wrong resource owner.
- Correct role but wrong tenant.
- Resource does not exist.
- Identifier tampering (path, query, body).
- Privileged user and explicitly permitted administrative flow.
- Revoked/expired credentials.

## Risk exceptions
Every exception must identify the requirement, reason, affected scope, compensating control, owner, approver, expiry date and remediation ticket. No permanent undocumented exception.
