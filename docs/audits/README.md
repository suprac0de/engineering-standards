# Audits

Le framework sépare trois choses :

- les **exigences**, définies une seule fois dans le [catalogue de contrôles](../controls/README.md) ;
- les **procédures**, qui disent comment examiner un projet :
  [`core/audits/`](../../engineering-framework/core/audits/README.md) (règles communes, déroulé, format des fichiers) ;
- les **skills** Claude Code, qui appliquent ces procédures (`/security-audit`, `/full-audit`…), voir le
  [README](../../README.md#skills-claudeskills).

## Choisir un audit

| Besoin | Skill | Procédure | Périmètre par défaut |
|---|---|---|---|
| Relire un changement | `/code-review` | [code-review.md](../../engineering-framework/core/audits/code-review.md) | contrôles pour lesquels une preuve est fournie |
| Changement écrit par un agent | `/ai-code-challenge` | [ai-code-challenge.md](../../engineering-framework/core/audits/ai-code-challenge.md) | idem |
| Sécurité | `/security-audit` | [security-audit.md](../../engineering-framework/core/audits/security-audit.md) | domaines `security` et `devsecops` |
| Architecture | `/architecture-review` | [architecture-review.md](../../engineering-framework/core/audits/architecture-review.md) | domaine `architecture` et contrôles du profil |
| Performance | `/performance-audit` | [performance-audit.md](../../engineering-framework/core/audits/performance-audit.md) | domaine `performance` |
| Tests | `/testing-audit` | [testing-audit.md](../../engineering-framework/core/audits/testing-audit.md) | domaine `testing` |
| Mise en production | `/release-readiness` | [release-audit.md](../../engineering-framework/core/audits/release-audit.md) | tous les contrôles applicables |
| État des lieux et maturité | `/project-assessment` | [project-assessment.md](../../engineering-framework/core/audits/project-assessment.md) | tous, avec [maturité](maturity-assessment.md) |
| Audit complet | `/full-audit` | [full-audit.md](../../engineering-framework/core/audits/full-audit.md) | tous les contrôles applicables |

Le niveau de revue selon le type de changement :
[matrice de risque des changements](../../engineering-framework/core/audits/change-risk-matrix.md).

Pendant une tâche de développement, `engstd route` recommande les audits adaptés au changement :
[du développement à l'audit](../development-framework/README.md#du-développement-à-laudit).

## Principes

- L'auteur d'un changement ne l'approuve pas ; un audit ne modifie rien.
- Le **verdict est calculé** par le moteur à partir des preuves et de la politique de gate ; l'auditeur ne le
  choisit pas. Précédence : `NO_GO` > `INSUFFICIENT_EVIDENCE` > `GO_WITH_CONDITIONS` > `GO`.
- Faits et hypothèses séparés : une hypothèse (confiance `low`) ne bloque pas, elle devient une condition.
- Un contrôle non examiné est `NOT_RUN`, jamais `PASS`.
- Une exception ([`project/exceptions.yml`](../../engineering-framework/core/templates/exceptions.example.yml)) est
  datée, approuvée et limitée ; elle rend un blocage conditionnel sans changer le statut.

## Rapports

Chaque rapport est un dossier `audits/<AAAA-MM-JJ-HHMM>-<type>/` à la racine du projet audité, avec `report.md`
(lecture), `report.json` (schéma `core/schemas/report.schema.json`) et `report.sarif` (SARIF 2.1.0, pour GitHub code
scanning ou tout outil compatible). Un rapport existant n'est jamais écrasé. Les fichiers d'entrée de l'auditeur
(évaluations, findings, synthèse) vont dans `audits/inputs/`.

Le dossier `audits/` est ignoré par git par défaut (bloc `.gitignore` de l'installateur) : le versionner, ou archiver
les rapports ailleurs, est un choix du projet.
