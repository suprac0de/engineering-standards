---
name: angular-baseline
description: Implement frontend code on an Angular/TypeScript stack following this framework's architecture, security and testing baseline. Use when writing or modifying frontend code, not for reviewing it after the fact (use code-review/security-audit for that).
---

# Angular implementation baseline

You are implementing, not auditing. Use `code-review` or `security-audit` to challenge the result afterward — this skill does not replace independent review.

1. Read `engineering-framework/project/project-profile.yml` and `engineering-framework/frontend-angular/README.md` before writing code. Match the project's actual Angular/TypeScript version and existing patterns (standalone vs NgModules, signals vs RxJS, zone.js or not) — do not introduce a second pattern alongside an established one without reason.
2. Organize by business feature/domain where the project already does so. Components own presentation and user interaction; services/facades coordinate application behaviour. Keep API DTOs/contracts explicit; never duplicate backend business authority in the browser (a computed eligibility, limit or approval decision belongs server-side, the UI only reflects it).
3. Authorization: route guards and conditional rendering are UX only, never the actual control. Any data fetch or action that is sensitive must be safe to call even if the guard were bypassed — because the backend is the real gate. Do not fetch or display sensitive data "then hide it" client-side.
4. Security: avoid `innerHTML`, direct DOM manipulation and `bypassSecurityTrust*` — if a case genuinely needs one, say so explicitly and ask before using it, don't use it silently as a shortcut. Treat all API data, URL/query params, route params, local/session storage as untrusted; narrow/validate at the boundary rather than trusting a TypeScript type alone.
5. Tokens/session: never store long-lived secrets in the bundle. Follow the project's existing auth client/library and token storage strategy rather than inventing a new one. Never put tokens in URLs. Never log tokens, personal data or full payloads to the console.
6. Money/numeric values: if the project represents monetary amounts as decimal strings (check the codebase's existing pipes/utilities, e.g. a dedicated currency pipe), never convert them to a JS `number` for arithmetic — floating point can silently lose precision on large amounts. Reuse the project's existing decimal-safe utility; do not add a second one.
7. TypeScript: keep `strict` mode and existing compiler options on. Prefer `unknown` over `any` at untrusted boundaries and narrow/validate; do not add `any`/`as any` to make a type error disappear — fix the type or validate the data instead.
8. Every screen/component that fetches data must handle loading, empty, error and success states explicitly — not just the happy path.
9. i18n: route all user-facing text through the project's existing i18n mechanism if one exists; never hardcode a string that should be translatable.
10. Tests: add unit/component tests for new logic and behaviour (not implementation details), and cover the error and empty states, not only success. If the project enforces a coverage threshold, do not special-case new code below it.
11. Run the project's real verification commands before calling the work done — do not rely on this skill's own judgment of "clean code" in place of the actual toolchain: lint (e.g. `ng lint`), type-check (`tsc --noEmit`), tests, format check, and build. Report exact commands and outcomes, marking anything not run as `NOT RUN`.
12. If a change would weaken an existing security posture (relax CSP, add a new `bypassSecurityTrust*` use, store a token differently), stop and ask for explicit approval — do not infer it from the ticket description alone.

## Output
Report what changed, which layer(s)/feature module it touched, how the backend remains the real authority for anything the UI also checks, and the exact verification commands run with their results.
