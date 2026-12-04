# External standards register

Pin the exact edition/version used by each project. Review the register at least quarterly and when a major framework version changes.

| Reference | Intended use | How to apply |
|---|---|---|
| OWASP ASVS 5.0.0 | Verifiable application security requirements | Select requirements by risk; track requirement IDs, evidence, status and exceptions |
| OWASP API Security Top 10 | API-specific threat coverage | Use as a threat checklist, not as a substitute for ASVS |
| OWASP Cheat Sheet Series | Implementation guidance | Consult the relevant sheet during design and code review |
| NIST SP 800-218 SSDF 1.1 | Secure development lifecycle | Map practices to planning, development, release and vulnerability response |
| ISO/IEC 25010:2023 | Product quality model | Turn relevant quality characteristics into measurable acceptance criteria |
| Spring Boot Reference | Framework behaviour/configuration | Match the deployed Spring Boot version |
| Spring Security Reference | Authentication/authorization/security features | Match the actual Spring Security version and threat model |
| Angular Security Best Practices | Angular/browser-side security | Review DOM, sanitizer, CSP, Trusted Types and XSRF integration |
| Angular Testing Guide | Frontend testing | Match the Angular version and test runner in use |
| TypeScript TSConfig Reference | Static type checking | Adopt strictness incrementally and deliberately |

Do not claim ISO certification or OWASP compliance merely because this framework is used. Maintain traceability from requirement → implementation → test/evidence → reviewer → decision.
