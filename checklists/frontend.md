# Frontend Angular checklist

- [ ] Angular/TypeScript versions and support status recorded.
- [ ] TypeScript strict mode enabled or exceptions documented.
- [ ] Backend remains authoritative for authentication and authorization.
- [ ] No sensitive secrets or privileged credentials in browser bundle.
- [ ] Token/session storage strategy threat-modelled; no tokens in URLs.
- [ ] No unsafe DOM APIs or unreviewed bypassSecurityTrust calls.
- [ ] AOT production build enabled.
- [ ] CSP and Trusted Types considered and tested in deployed hosting.
- [ ] XSRF client/server integration verified if cookie authentication is used.
- [ ] API payloads validated/narrowed at runtime where trust boundary requires it.
- [ ] Errors and telemetry do not leak sensitive payloads.
- [ ] Lazy loading and bundle budgets reviewed.
- [ ] Keyboard/focus/accessibility checks completed for critical flows.
- [ ] Unit/component/service tests and critical E2E tests pass.
