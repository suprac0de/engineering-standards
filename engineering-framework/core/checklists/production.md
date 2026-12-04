# Production release checklist

- [ ] Correct commit, version, artifact and environment confirmed.
- [ ] Build, tests, lint and static analysis pass.
- [ ] Dependency/SCA, secret, container and IaC scans reviewed.
- [ ] No unresolved Critical/High security finding without authorized exception.
- [ ] Authorization negative tests pass, including cross-user/cross-tenant tests.
- [ ] Configuration and secrets loaded from approved runtime source.
- [ ] Debug mode, dev credentials and unnecessary management endpoints disabled.
- [ ] TLS, cookies, CORS, CSP and security headers verified on deployed endpoint.
- [ ] Migrations and data compatibility validated.
- [ ] Backup restoration and rollback plan verified.
- [ ] Monitoring, alerting, logs and runbooks ready.
- [ ] Performance/capacity checks meet project SLO.
- [ ] Business, technical and release approvals recorded.
