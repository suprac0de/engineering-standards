# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is
A **governance framework distributed as files**, not an application: no build, no lint, no tests. It is written in French (docs, skills, script messages) — keep new content in French. Target stack it governs: Java/Spring Boot/Spring Security + Angular/TypeScript, architecture-agnostic. `README.md` is the full user-facing doc (install, skills table, usage flow).

The repo is cloned by `scripts/install.sh` / `scripts/install.ps1` into **other** projects. Only two things get installed there: `.claude/skills/` and `engineering-framework/`. `README.md`, `LICENSE` and `scripts/` are not installed.

## Two distinct CLAUDE.md files
- This file (repo root): guidance for editing the framework itself.
- `engineering-framework/CLAUDE.md`: the engineering rules shipped to adopting projects (mission, verification, completion report). Editing it changes the behaviour of every project that installs the framework. The install scripts point the target project's own `CLAUDE.md` at it via a marked block.

Note the path convention: files inside `engineering-framework/` reference each other relative to that folder (`policies/...`), while skills reference them from the target project root (`engineering-framework/policies/...`).

## Architecture
- `.claude/skills/<name>/SKILL.md` — 8 skills (2 implementation: `spring-boot-baseline`, `angular-baseline`; 6 independent review: `code-review`, `security-audit`, `architecture-review`, `full-audit`, `release-readiness`, `remediate-findings`). Skills are thin procedures that read the policies/checklists/templates under `engineering-framework/` and `project/project-profile.yml`. Review skills must not fix code; only `remediate-findings` does, on an explicitly selected finding.
- `engineering-framework/` — content skills consume: `policies/`, `checklists/`, `standards/` (pinned external versions, e.g. ASVS 5.0.0), `templates/` (report/finding/ADR), `architecture/`, `quality-gates/`, `backend-spring/`, `frontend-angular/`, `audits/` (procedure notes), `project/project-profile.yml`.
- Core principles baked into everything (keep consistent when editing): implementer never self-approves; unrun check is `NOT RUN`, never `PASS`; real project versions/profile override generic examples; `REPLACE_ME` in the profile means "undefined", not a value.
- `reporting_language` in `project-profile.yml` defaults to French when unset/`REPLACE_ME`; every skill is expected to honour it.

## Install scripts (`scripts/`)
`install.sh` (bash) and `install.ps1` (PowerShell) are **parallel implementations — any behaviour change must be made in both**. They shallow-clone the GitHub repo (`suprac0de/engineering-standards`, `main`) into a temp dir, so they install what is **pushed**, not your local working tree. Behaviour to preserve:
- Replaces `.claude/skills/` and the content dirs of `engineering-framework/` on each run (hard-coded directory list in the `for dir in ...` loop — add new top-level content dirs there).
- `project/project-profile.yml`: created only if missing, never overwritten; auto-detects versions/build tool/package manager from `pom.xml`, `build.gradle(.kts)`, `package.json` (also under `backend/` and `frontend/`). Business/security fields stay `REPLACE_ME`.
- `quality-gates/commands.md`: fully regenerated each run from detected tooling/CI; undetected items are reported explicitly, not guessed. `commands.example.md` is the untouched generic template.
- Target `CLAUDE.md` and `.gitignore`: only the block between `<!-- engineering-framework:start/end -->` / `# engineering-framework:start/end` markers is created/refreshed; the rest is never touched. The ignore block covers `.claude/skills` framework skills, `engineering-framework/` and `audits/`.
- `full-audit` writes reports to `audits/<date-heure>-full-audit.md` in the audited project (not to be confused with `engineering-framework/audits/`).

Quick syntax check after editing: `bash -n scripts/install.sh`. To exercise it locally, run it against a scratch directory (it clones from GitHub, so push first or expect the old version).

## When adding or renaming a skill
Update, in sync: the skill folder, the skills table and counts in `README.md`, the skill list in `engineering-framework/CLAUDE.md`, and the skill list inside the pointer block emitted by both install scripts.
