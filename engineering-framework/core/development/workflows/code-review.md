# Workflow — Revue de code demandée

Type `review` de la table de routage. Tailles, notation des étapes et règles communes : [README.md](README.md).

Ce workflow ne fait que préparer et lancer la revue : la revue elle-même est l'audit existant, skill `code-review`,
procédure `core/audits/code-review.md`. Il n'en est pas une seconde version.

## Déclenchement
Une revue d'un diff, d'une branche ou d'une demande de fusion est demandée, ou un workflow de développement la
recommande en fin de tâche.

## Informations nécessaires
- Le périmètre : commit de base et tête, ou demande de fusion.
- Le besoin ou les critères d'acceptation du changement.
- L'auteur du changement, pour juger de l'indépendance.

## Étapes
1. `[tous]` **Vérifier l'indépendance** — si l'agent a écrit ou modifié ce changement dans la conversation en cours, ne
   pas lancer la revue : passer la main à une nouvelle conversation (`core/audits/README.md`, `DSO-REVIEW-001`).
2. `[tous]` **Délimiter** — base, tête, diff ; critères d'acceptation.
3. `[tous]` **Classer** — `core/audits/change-risk-matrix.md` fixe les contrôles minimaux et les audits
   complémentaires.
4. `[tous]` **Lancer la revue** — skill `code-review` ; recommander les audits complémentaires de la matrice
   (`security-audit`, `architecture-review`, `performance-audit`, `testing-audit`, `ai-code-challenge`).
5. `[tous]` **Ne pas corriger** — une correction est un acte séparé : `remediate-findings`, sur un finding
   explicitement sélectionné.

## Skills sollicitées
| Taille | Skills |
|---|---|
| toutes | `code-review` |

Audits complémentaires selon la matrice : `security-audit`, `architecture-review`, `performance-audit`,
`testing-audit`, `ai-code-challenge`.

## Validations
- Le rapport est produit par le moteur (`engstd report --kind code-review`) et son verdict calculé ; sans Python,
  rapport manuel avec les vérifications du moteur `NOT_RUN`.
- Chaque finding a un emplacement et une preuve.

## Livrables
- Rapport de revue (Markdown, JSON, SARIF) sous `audits/`.

## Conditions de sortie
Rapport produit, verdict du moteur rapporté tel quel ; l'agent ne déclare jamais lui-même un verdict.

## Intervention humaine
- Décision sur les findings : correction, report ou exception de risque (`DSO-EXC-001`).
- Fusion : décision humaine.
