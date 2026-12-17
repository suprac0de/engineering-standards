# Workflow — Optimisation de performance

Type `performance` de la table de routage (taille minimale `small`). Tailles, notation des étapes et règles
communes : [README.md](README.md).

## Déclenchement
Lenteur constatée, objectif de performance non tenu, consommation de ressources excessive. Pas pour : une
« optimisation » sans symptôme mesuré (`PERF-MEASURE-001`).

## Informations nécessaires
- Objectif mesurable issu du besoin (`PERF-SLO-001`) ou symptôme mesuré (temps, requêtes, mémoire, taille de bundle).
- Environnement de mesure autorisé, volume de données réaliste, protocole reproductible.
- Profils, plans de requête, métriques existantes.

## Étapes
1. `[small+]` **Mesurer avant** — reproduire et mesurer selon un protocole noté. Sans mesure possible, le dire et ne
   pas optimiser à l'aveugle.
2. `[small+]` **Localiser le goulot** — profilage, plans de requête, requêtes N+1, pagination, tailles de réponse,
   pools, bundle (`PERF-DB-001`, `PERF-RES-001`, `PERF-FE-001`).
3. `[small+]` **Sécuriser le comportement** — tests existants verts ; tests ajoutés si le code touché n'est pas couvert
   (`test-engineer`).
4. `[complex]` **Comparer les options** — index, requête, algorithme, cache (justesse, invalidation, données
   sensibles), asynchronisme ; coût en complexité (`feature-architect`, `ARC-SIMPLE-001`).
5. `[small+]` **Optimiser** — un changement à la fois.
6. `[small+]` **Mesurer après** — même protocole ; ne garder que les gains prouvés.
7. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
8. `[complex]` **Documenter** — protocole, mesures, décision, budgets (`documentation-engineer`).
9. `[small+]` **Clore** — chiffres avant et après dans le compte rendu ; à partir de `standard`, avec
   `feature-completion`.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `test-engineer` |
| `standard` | `test-engineer`, `feature-completion` |
| `complex` | `feature-architect`, `test-engineer`, `documentation-engineer`, `feature-completion` |

Plus la skill technologique. Audits recommandés : `code-review` à partir de `standard` ; `performance-audit` pour
`complex`.

Angles de challenge (`engineering-challenge`) : `small` : `performance` ; `standard` : `performance` ; `complex` :
`architecture`, `performance`. S'y ajoutent ceux des signaux.

## Validations
- Mesures avant et après selon le même protocole, dans le compte rendu.
- Comportement préservé (tests verts) ; justesse du cache démontrée s'il y en a un.

## Livrables
- Changement, mesures, tests, compte rendu ; documentation des budgets ou du cache si ajoutés.

## Conditions de sortie
`READY_FOR_REVIEW` si le gain est mesuré et le comportement préservé. Gain non mesurable : `INCOMPLETE`, le
changement n'est pas présenté comme une amélioration.

## Intervention humaine
- Test de charge : uniquement sur un environnement autorisé, avec accord (`PERF-LOAD-001`).
- Cache de données personnelles ou sensibles, changement de cohérence (asynchronisme) : décision explicite.
