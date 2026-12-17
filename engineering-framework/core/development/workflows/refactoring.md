# Workflow — Refactoring

Type `refactoring` de la table de routage. Tailles, notation des étapes et règles communes : [README.md](README.md).

## Déclenchement
Améliorer la structure du code sans changer son comportement observable, pour un problème concret : duplication de
règles, couplage, testabilité, lisibilité. Pas pour : changer un comportement ([feature-development.md](feature-development.md),
[bug-fixing.md](bug-fixing.md)), changer de technologie ou de version majeure
([legacy-modernization.md](legacy-modernization.md)), traiter un registre de dette
([technical-debt-reduction.md](technical-debt-reduction.md)).

## Informations nécessaires
- Le problème à résoudre et l'objectif vérifiable (dépendance supprimée, duplication retirée, classe scindée…).
- Le périmètre et ce qui ne doit pas changer : API publiques, schéma, comportement, format des journaux.
- Les tests qui couvrent le code touché et leur fiabilité.

## Étapes
1. `[small+]` **Délimiter** — objectif, périmètre, invariants à préserver. Un refactoring qui change une API publique
   ou un comportement n'en est plus un : reclasser.
2. `[small+]` **Sécuriser par des tests** — tests existants verts avant de commencer ; tests de caractérisation là où
   le comportement n'est pas couvert (`test-engineer`).
3. `[complex]` **Concevoir la cible** — structure visée, étapes intermédiaires toujours compilables, frontières de
   modules (`feature-architect`, `ARC-BOUND-001`, `ARC-DEP-001`) ; ADR si la structure des modules change.
4. `[small+]` **Transformer par petites étapes** — chaque étape compile et passe les tests ; pas de changement de
   comportement ni de reformatage massif sans rapport mélangé au refactoring.
5. `[small+]` **Vérifier** — mêmes tests, mêmes résultats ; build et lint ; `engstd fitness` si
   `project/architecture-rules.yml` existe.
6. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
7. `[complex]` **Documenter** — nouvelle structure, ADR, règles d'architecture mises à jour (`documentation-engineer`).
8. `[small+]` **Clore** — compte rendu ; à partir de `standard`, avec `feature-completion`.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `test-engineer` |
| `standard` | `test-engineer`, `feature-completion` |
| `complex` | `feature-architect`, `test-engineer`, `documentation-engineer`, `feature-completion` |

Plus la skill technologique du composant touché. Audits recommandés : `code-review` à partir de `standard`,
`architecture-review` pour `complex`.

Angles de challenge (`engineering-challenge`) : `standard` : `design` ; `complex` : `architecture`, `design`. S'y
ajoutent ceux des signaux.

## Validations
- Comportement préservé : tests de caractérisation et tests existants verts, assertions inchangées (un renommage d'API
  interne dans un test est justifié dans le compte rendu).
- L'objectif est atteint et vérifiable (dépendance absente, duplication retirée…).

## Livrables
- Code restructuré, tests de caractérisation ajoutés, documentation et ADR si la structure change, compte rendu.

## Conditions de sortie
`READY_FOR_REVIEW` si l'objectif est atteint, le comportement préservé et prouvé par les tests. Une étape laissée à
mi-chemin est `INCOMPLETE`, avec l'état exact du code.

## Intervention humaine
- `complex` : valider la structure cible avant de transformer.
- Changement d'une API publique, d'un schéma ou d'une frontière de module : décision explicite.
