# CI quality gate policy

## Pull request / merge request
1. Formatting and lint.
2. Compile/type-check.
3. Unit tests.
4. Relevant integration tests.
5. Static analysis.
6. Dependency and secret scanning.
7. Changed-code review; security review for sensitive changes.
8. Publish reports and test artifacts.

## Nightly / scheduled
- Full test suite.
- Dynamic scan against authorized test deployment.
- Container/IaC scan.
- Dependency freshness and vulnerability review.
- Performance smoke/load tests for critical flows.

## Release
- Repeat release-critical checks on the exact release commit.
- Verify artifact provenance/SBOM where supported.
- Confirm no unaccepted Critical/High findings.
- Human approval and rollback readiness.

A pipeline is a control, not proof that the system is secure. Record tool versions, exclusions, false-positive decisions and scan scope.
