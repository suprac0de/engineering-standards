---
name: feature-completion
description: Vérifier qu'une tâche de développement est terminée avant de la rendre (definition of done) — relecture du diff, critères d'acceptation, vérifications exécutées et NOT_RUN, impacts, audits recommandés et compte rendu de livraison. Ne déclare jamais la conformité.
---

# Vérification de fin de tâche

Vous vérifiez que les preuves existent et vous rendez compte. Ce n'est pas un audit : vous ne jugez pas la conformité
et vous n'approuvez pas votre propre travail (`DSO-REVIEW-001`). L'état final est `READY_FOR_REVIEW`, `INCOMPLETE` ou
`BLOCKED`, jamais « conforme ».

## Étapes
Suivre `engineering-framework/core/development/workflows/feature-completion.md` :
1. Rassembler : `git status`, diff complet par rapport à la base, fichiers non suivis ; classification et workflow
   suivi (`engstd route` si disponible).
2. Relire le diff : changements involontaires, code de débogage ou commenté, TODO non suivis (`CQ-DEAD-001`), secrets
   ou données réelles (`SEC-SECRET-001`), fichiers générés ajoutés par erreur.
3. Relier chaque critère d'acceptation à un test ou à une vérification nommée ; lister ceux qui ne le sont pas
   (`TST-ACCEPT-001`).
4. Exécuter les vérifications : ciblées, puis build, lint et tests du projet, puis
   `python3 engineering-framework/tools/engstd.py gate` si Python est disponible. Seul ce qui a été exécuté dans la
   session est rapporté comme exécuté ; le reste est `NOT_RUN`.
5. Contrôler une à une les conditions de sortie du workflow suivi.
6. Contrôler les skills et les challenges retenus par le routage : skills invoquées ou non, angles passés ou non,
   chacun avec la raison ; une observation `critical` ou `high` de confiance `high` non traitée ni acceptée par
   l'utilisateur interdit `READY_FOR_REVIEW`.
7. Décrire les impacts : base de données, configuration, déploiement, API, dépendances.
8. Lister les audits recommandés (sortie de `engstd route`, `engineering-framework/core/audits/change-risk-matrix.md`)
   et préciser qu'ils sont menés par quelqu'un d'autre que l'auteur.
9. Rédiger le compte rendu avec `engineering-framework/core/templates/delivery-report.md` et l'état qui découle des
   conditions de sortie.
10. Proposer un texte prêt à coller dans la pull request : critères et décisions validés, vérifications, findings
    ouverts. `audits/` est ignoré par Git par défaut : un relecteur ne le voit pas.

## Charger à la demande
| Fichier | Quand |
|---|---|
| `engineering-framework/core/development/workflows/feature-completion.md` | toujours |
| `engineering-framework/core/templates/delivery-report.md` | rédaction du compte rendu |
| `engineering-framework/core/development/workflows/README.md` | conditions de sortie du workflow suivi |

## Règles
- Une vérification non exécutée n'est jamais présentée comme réussie ; un échec est rapporté tel quel.
- Ne pas corriger en silence ce que la relecture révèle : le signaler, puis corriger dans le périmètre de la tâche ou
  le laisser en action restante.
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
