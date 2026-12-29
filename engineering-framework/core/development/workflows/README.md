# Workflows de développement

Un workflow décrit comment mener un type de tâche, de la compréhension du besoin au compte rendu. La skill
`development-workflow` en est le point d'entrée : elle classe la tâche (type, taille, signaux), l'annonce, interroge la
table de routage ([`../routing.yml`](../routing.yml), commande `engstd route`) et suit le workflow retenu.

| Type (`--type`) | Workflow | Taille minimale |
|---|---|---|
| `feature` | [feature-development.md](feature-development.md) | — |
| `bug-fix` | [bug-fixing.md](bug-fixing.md) | — |
| `refactoring` | [refactoring.md](refactoring.md) | — |
| `legacy-modernization` | [legacy-modernization.md](legacy-modernization.md) | `standard` |
| `api` | [api-development.md](api-development.md) | `small` |
| `database` | [database-change.md](database-change.md) | `small` |
| `security-fix` | [security-fix.md](security-fix.md) | `small` |
| `performance` | [performance-optimization.md](performance-optimization.md) | `small` |
| `technical-debt` | [technical-debt-reduction.md](technical-debt-reduction.md) | — |
| `review` | [code-review.md](code-review.md) | — |
| `completion` | [feature-completion.md](feature-completion.md) | — |

Chaque workflow a les mêmes sections : Déclenchement, Informations nécessaires, Étapes, Skills sollicitées,
Validations, Livrables, Conditions de sortie, Intervention humaine.

## Tailles et notation des étapes

| Taille | Exemples | Workflow |
|---|---|---|
| `trivial` | texte, libellé, configuration non sensible, renommage local | aucun (sauf revue et fin de tâche) |
| `small` | correction locale à un composant, sans contrat, schéma ni sécurité modifiés | étapes `[tous]` et `[small+]` |
| `standard` | plusieurs fichiers ou un contrat (API, DTO, événement) | étapes jusqu'à `[standard+]` |
| `complex` | plusieurs composants, données, sécurité, migration, dépendance structurante, architecture | toutes les étapes |

Chaque étape commence par la plus petite taille à laquelle elle s'applique : `[tous]`, `[small+]`, `[standard+]` ou
`[complex]`. Une étape dont la taille n'est pas atteinte n'est pas exécutée. Un type ou un signal peut relever la
taille (taille minimale) : la taille effective est celle qu'annonce `engstd route`.

Tâche `trivial` : appliquer les règles de `CLAUDE.md` sans workflow — lire le code touché, faire le plus petit
changement, exécuter la vérification ciblée, rendre un compte rendu court (changement, vérification exécutée et son
résultat, vérifications `NOT_RUN`).

## Règles communes

1. **Classer et annoncer.** Type, taille et signaux sont annoncés à l'utilisateur avant d'implémenter, avec la sortie
   de `engstd route --explain` si Python est disponible. L'utilisateur peut corriger la classification.
2. **Reclasser.** Si le travail révèle un signal non prévu (authentification, données d'un autre tenant, migration…)
   ou une taille supérieure, s'arrêter, relancer le routage et annoncer le changement.
3. **Comprendre avant de modifier.** Profil du projet, ADR, code voisin, conventions et versions réelles (étapes 1 à 3
   de « Avant de modifier du code » dans `CLAUDE.md`).
4. **Rester dans le périmètre.** Plus petit changement cohérent ; un défaut repéré ailleurs est signalé, pas corrigé
   sans accord.
5. **S'arrêter pour décider.** Migration destructive, suppression de données, affaiblissement d'un contrôle de
   sécurité, nouvelle dépendance structurante, mise à jour majeure d'une dépendance, changement d'architecture :
   demander, ne jamais déduire l'accord d'un silence.
6. **Prouver.** Commandes exactes et résultats ; une vérification non exécutée est `NOT_RUN`, jamais réussie. Ne
   jamais supprimer, désactiver ni affaiblir un test pour obtenir un build vert.
7. **Ne pas s'auto-approuver.** Un workflow se termine par un compte rendu
   ([`../../templates/delivery-report.md`](../../templates/delivery-report.md)) et un état (`READY_FOR_REVIEW`,
   `INCOMPLETE`, `BLOCKED`), jamais par « conforme ». La revue indépendante est faite par quelqu'un d'autre que
   l'auteur (`DSO-REVIEW-001`).
8. **Citer le catalogue.** Les exigences sont des contrôles du catalogue, cités par identifiant ; une recommandation
   sans contrôle est présentée comme « recommandation non référencée ».
9. **Sans Python.** Lire `routing.yml` et appliquer la table à la main, en le signalant ; marquer `NOT_RUN` ce qui
   exige le moteur.
10. **Challenger avant de clore.** Les angles de challenge retenus par le routage
    ([`../challenges/`](../challenges/README.md), skill `engineering-challenge`) sont appliqués à l'étape
    « Challenger ». Une observation `critical` ou `high` de confiance `high` est traitée ou acceptée explicitement par
    l'utilisateur avant l'état `READY_FOR_REVIEW` ; le challenge ne remplace pas les audits recommandés.
11. **Invoquer les skills retenues.** Chaque skill de la sortie de `engstd route` est invoquée (outil Skill) à
    l'étape qui la cite ; une rule chargée d'elle-même ne la remplace pas, sauf pour une skill marquée facultative à
    cette taille (`optional_skills` de `routing.yml`), dont la rule nommée porte l'essentiel. Le compte rendu nomme
    les skills retenues non invoquées, avec la raison.
