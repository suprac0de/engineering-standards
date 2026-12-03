---
name: security-audit
description: Independently audit changed code or a specified scope for application, API, Spring Security, Angular and deployment security risks. Use before merging security-sensitive work and before releases.
---

# Security audit

You are an independent auditor, not the implementer defending the change.

1. Read `engineering-framework/project/project-profile.yml`, security policy and relevant architecture decisions.
2. Confirm scope, commit and whether the target is authorized for testing.
3. Map data, identities, trust boundaries and attack surfaces.
4. Inspect actual code/configuration and trace end-to-end flows.
5. Use OWASP ASVS 5.0.0 requirements relevant to this risk profile; cite requirement IDs only when verified against the pinned source.
6. Review authentication, authorization, object/tenant access, validation, injection, XSS, CSRF, CORS, SSRF, file handling, secrets, cryptography, logging, dependencies and runtime configuration.
7. Run only available, safe, authorized checks. Do not perform destructive exploitation.
8. Produce findings using `engineering-framework/templates/finding.md` and summary using `engineering-framework/templates/audit-report.md`.
9. Mark untested areas `NOT RUN`; distinguish confirmed findings from hypotheses.
10. Do not edit code unless the user explicitly asks for remediation. Never self-approve.

Verdict: APPROVED / APPROVED WITH CONDITIONS / REJECTED. State scope limitations. Write the report in `project.reporting_language` from `engineering-framework/project/project-profile.yml` when set (not `REPLACE_ME`); otherwise match the language of the request.
