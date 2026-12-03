# Release readiness procedure

## Release evidence
- Exact commit/tag and build artifact identity.
- Build reproducibility and dependency lock/SBOM where supported.
- Unit, integration, API and critical E2E test reports.
- Static analysis, dependency, secret and container scan reports.
- No unresolved Critical/High findings unless formally risk-accepted by authorized owner.
- Database migration tested against representative data; backup/restore and rollback plan.
- Runtime configuration reviewed; debug/dev endpoints disabled or protected.
- TLS, security headers, CORS, CSP and cookie settings verified in deployed environment.
- Observability, alerting, dashboards and runbook available.
- Capacity/performance checks completed against project SLO.
- Deployment and rollback steps rehearsed.
- Business owner and technical/release approver sign-off.

## Decision
GO only when mandatory gates pass and residual risks are explicitly accepted. A green CI pipeline alone is not a release approval.
