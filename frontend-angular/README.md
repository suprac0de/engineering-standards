# Frontend Angular / TypeScript baseline

## Architecture
- Organize by business feature/domain rather than only technical file type where suitable.
- Components own presentation and user interaction; services/facades coordinate application behaviour.
- Keep API DTOs/contracts explicit; do not duplicate backend business authority in the browser.
- Use route-level lazy loading where beneficial; keep state ownership explicit.
- Avoid giant components/services, circular imports and shared mutable global state.

## Security
- Frontend route guards improve UX but are not authorization controls; backend must enforce access.
- Treat all API data, URL parameters, local storage and user input as untrusted.
- Avoid direct DOM manipulation; avoid `innerHTML` and `bypassSecurityTrust*` unless a security-reviewed, narrowly scoped case is approved.
- Keep Angular AOT for production.
- Configure CSP and consider Trusted Types based on deployment/browser compatibility.
- Understand Angular HttpClient XSRF support and ensure server-side validation is configured; client helper alone is not protection.
- Never store long-lived secrets in frontend bundles or source maps.
- Avoid tokens in URLs; protect browser storage according to the chosen session/token threat model.
- Do not log tokens, personal data or sensitive payloads.

## TypeScript
- Enable `strict` where possible.
- Consider `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitReturns`, `noFallthroughCasesInSwitch`.
- Prefer `unknown` over `any` at untrusted boundaries; narrow/validate runtime data.
- Use discriminated unions for state and API outcomes where helpful.
- Do not treat compile-time types as runtime validation.

## Performance/accessibility
- Track production bundle budgets and lazy-load heavy features.
- Avoid unnecessary subscriptions and memory leaks; use lifecycle-aware patterns.
- Use OnPush/signals/change detection deliberately based on Angular version and measured needs.
- Paginate/virtualize large datasets.
- Test keyboard navigation, labels, focus, contrast and screen-reader semantics for critical flows.
