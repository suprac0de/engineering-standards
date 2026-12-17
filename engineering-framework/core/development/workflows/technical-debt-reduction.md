# Workflow — Réduction de dette technique

Type `technical-debt` de la table de routage. Tailles, notation des étapes et règles communes : [README.md](README.md).

## Déclenchement
Rembourser une dette identifiée et suivie (`MNT-DEBT-001`) : registre de dette, finding accepté, TODO tracé, code
mort, contournement temporaire à retirer, dépendance obsolète.

## Informations nécessaires
- L'élément de dette, son coût constaté (incidents, lenteur de modification, risque) et sa priorité.
- Le périmètre convenu et le suivi (ticket, registre) à mettre à jour.

## Étapes
1. `[small+]` **Choisir un élément** — un élément de dette à la fois, avec son objectif vérifiable.
2. `[small+]` **Sécuriser par des tests** — tests du comportement touché (`test-engineer`).
3. `[complex]` **Planifier** — ordre, étapes, risques, coexistence (`feature-architect`).
4. `[small+]` **Traiter selon la nature** — structure : étapes de [refactoring.md](refactoring.md) ; version de
   plateforme : [legacy-modernization.md](legacy-modernization.md) ; code mort : prouver qu'il est inutilisé
   (références, réflexion, configuration, appels externes) avant de le retirer (`CQ-DEAD-001`).
5. `[small+]` **Vérifier** — build, tests, lint.
6. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
7. `[complex]` **Documenter** — changements de structure ou de procédure (`documentation-engineer`).
8. `[small+]` **Clore** — compte rendu, suivi de la dette mis à jour ; à partir de `standard`, avec
   `feature-completion`.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `test-engineer` |
| `standard` | `test-engineer`, `feature-completion` |
| `complex` | `feature-architect`, `test-engineer`, `documentation-engineer`, `feature-completion` |

Plus la skill technologique. Audit recommandé à partir de `standard` : `code-review`.

Angles de challenge (`engineering-challenge`) : `standard` : `technical-debt` ; `complex` : `architecture`,
`technical-debt`. S'y ajoutent ceux des signaux.

## Validations
- Comportement préservé ; objectif de l'élément atteint et vérifiable.
- Le suivi de la dette reflète l'état réel (fermé, réduit, reporté avec raison).

## Livrables
- Changement, tests, suivi de dette mis à jour, compte rendu.

## Conditions de sortie
`READY_FOR_REVIEW` si l'élément est traité, vérifié et son suivi mis à jour.

## Intervention humaine
- Retrait d'une fonctionnalité, d'une API ou d'une option encore documentée : décision explicite.
- Mise à jour majeure de dépendance : accord explicite.
