# Change risk matrix

| Change type | Minimum independent review |
|---|---|
| Copy, styling, low-risk UI text | Code review + frontend tests |
| New Angular feature/API consumption | Code review + frontend security checklist + API contract tests |
| New endpoint or DTO | Backend review + validation + auth negative tests + API tests |
| Authentication/session/JWT/roles | Security audit + threat review + dedicated tests |
| Multi-tenant/data ownership logic | Security audit + cross-tenant tests |
| Database schema/migration | Architecture/data review + migration test + restore/rollback plan |
| File upload/download | Security audit for type, size, storage, authorization and content handling |
| Payments/financial workflow | Threat modelling + idempotency/concurrency review + audit trail + reconciliation tests |
| External integration/webhook | Signature/authentication + replay + timeout/retry + data minimization review |
| Infrastructure/deployment/secrets | Security/configuration review + release readiness |
| New service/event architecture | Architecture review + distributed failure and observability review |
