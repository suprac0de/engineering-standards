# Workflow — Nouvelle fonctionnalité

Type `feature` de la table de routage. Tailles, notation des étapes et règles communes : [README.md](README.md).

## Déclenchement
Ajout d'un comportement visible par un utilisateur, un consommateur d'API ou un autre système. Pas pour : corriger un
comportement existant ([bug-fixing.md](bug-fixing.md)), restructurer sans changer le comportement
([refactoring.md](refactoring.md)), concevoir d'abord un contrat d'API ([api-development.md](api-development.md)),
changer seulement un schéma ([database-change.md](database-change.md)).

## Informations nécessaires
- Le besoin : demande, ticket ou critères d'acceptation ; à défaut, ce qu'en comprend l'agent, à faire confirmer.
- `project/project-profile.yml` (exposition, données, authentification, versions) et les ADR concernés.
- Le code voisin : modules touchés, conventions, tests existants, commandes de build et de test du projet.
- La sortie de `engstd route --type feature --size <taille> [--signal …] --explain` si Python est disponible.

## Étapes
1. `[small+]` **Comprendre l'existant** — lire le code voisin, les appelants et les tests ; repérer les conventions à
   suivre (`MNT-CONSIST-001`). Annoncer la classification.
2. `[standard+]` **Préciser le besoin** — critères d'acceptation vérifiables, cas limites, erreurs, refus d'accès,
   questions ouvertes (`requirements-engineer`).
3. `[standard+]` **Concevoir** — impacts, options comparées, solution retenue, risques, stratégie de tests
   (`feature-architect`). Contrat d'API avec `api-designer` si un endpoint ou un DTO change ; schéma avec
   `database-engineer` si les données changent ; ADR si la décision est structurante (`ARC-ADR-001`).
4. `[small+]` **Annoncer le plan** — fichiers touchés, ordre, tests prévus. Pour `complex`, attendre la validation.
5. `[small+]` **Implémenter** — par petits incréments, avec la skill technologique du composant touché
   (`spring-boot-baseline`, `angular-baseline`) et `secure-coding-guardian` quand un signal de sécurité est présent
   ou que la taille est `complex`.
6. `[small+]` **Tester** — comportement nominal, cas négatifs et limites, refus d'accès si une ressource est protégée
   (`test-engineer`, `TST-NEG-001`, `TST-AUTHZ-001`).
7. `[small+]` **Vérifier** — commandes ciblées puis plus larges (build, lint, tests, `engstd gate`) ; relire le diff
   complet.
8. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
9. `[small+]` **Documenter** — documentation touchée par le changement (API, configuration, README) ; pour `complex`,
   avec `documentation-engineer`.
10. `[small+]` **Clore** — compte rendu selon `core/templates/delivery-report.md` ; à partir de `standard`, avec
   `feature-completion`, qui vérifie aussi les conditions de sortie et liste les audits recommandés.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `test-engineer` |
| `standard` | `requirements-engineer`, `feature-architect`, `test-engineer`, `feature-completion` |
| `complex` | `requirements-engineer`, `feature-architect`, `secure-coding-guardian`, `test-engineer`, `documentation-engineer`, `feature-completion` |

S'y ajoutent la skill technologique du composant touché et les skills des signaux (`api-designer`,
`database-engineer`…), listées par `engstd route --explain`. Audit recommandé à partir de `standard` : `code-review`,
plus ceux des signaux.

Angles de challenge (`engineering-challenge`) : `complex` : `architecture`, `design`, `tests`. S'y ajoutent ceux des
signaux.

## Validations
- Chaque critère d'acceptation est couvert par un test ou une vérification nommée.
- Les tests ajoutés échoueraient sans le changement ; aucun test supprimé, désactivé ou affaibli.
- Build, lint et tests du projet exécutés, résultats rapportés ; le reste est `NOT_RUN`.
- Contrôles désignés par les signaux examinés pendant l'implémentation (ceux qu'`engstd route` marque applicables).

## Livrables
- Code et tests ; documentation mise à jour ; ADR si la décision est structurante.
- Compte rendu de livraison.

## Conditions de sortie
`READY_FOR_REVIEW` seulement si les critères d'acceptation sont couverts, les vérifications exécutées et réussies,
aucune question bloquante ouverte et les impacts (données, configuration, déploiement, API) décrits. Sinon
`INCOMPLETE` (manques listés) ou `BLOCKED` (décision attendue).

## Intervention humaine
- `standard` : confirmer la classification et les critères d'acceptation avant d'implémenter.
- `complex` : valider les exigences, puis la conception (ADR) avant d'implémenter.
- Toujours : les arrêts de la règle commune 5 et la revue indépendante avant fusion (`DSO-REVIEW-001`).
