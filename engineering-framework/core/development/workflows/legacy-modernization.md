# Workflow — Modernisation d'un existant

Type `legacy-modernization` de la table de routage (taille minimale `standard`). Tailles, notation des étapes et
règles communes : [README.md](README.md).

## Déclenchement
Faire évoluer une technologie, une version majeure de framework ou de plateforme, ou un module ancien, en maintenant
le service. Pas pour : une mise à jour corrective de dépendance (dans la tâche qui en a besoin, `MNT-DEPS-001`), un
refactoring local ([refactoring.md](refactoring.md)).

## Informations nécessaires
- Versions réelles (`engstd detect`, fichiers de build) et version cible, avec sa période de support
  (`MNT-VERSION-001`).
- Notes de migration officielles de l'éditeur pour chaque version majeure franchie.
- Usages des API retirées ou dépréciées, dépendances incompatibles, couverture de tests des parcours critiques.
- Contraintes : compatibilité à préserver, fenêtre de déploiement, retour arrière.

## Étapes
1. `[standard+]` **Inventorier** — versions, dépendances, usages des API concernées, tests disponibles.
2. `[standard+]` **Lire les sources officielles** — notes de migration et guides de mise à jour de la version cible,
   cités dans le compte rendu ; ne rien supposer de mémoire.
3. `[standard+]` **Poser un filet de sécurité** — tests de caractérisation des parcours critiques (`test-engineer`).
4. `[complex]` **Préciser les exigences** — ce qui doit rester compatible, pour qui (`requirements-engineer`).
5. `[standard+]` **Choisir la stratégie** — incrémentale (coexistence, étrangleur, drapeau de fonctionnalité) ou en
   une fois, retour arrière (`REL-ROLLBACK-001`), ADR (`feature-architect`, `ARC-ADR-001`).
6. `[standard+]` **Migrer par étapes vérifiées** — chaque étape compile et passe les tests ; pas de nouvelle
   fonctionnalité mêlée à la migration.
7. `[standard+]` **Vérifier** — build, tests, `engstd gate`, `engstd detect` (nouvelles versions reconnues et prises
   en charge).
8. `[standard+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
9. `[standard+]` **Documenter** — procédure, configuration modifiée, ADR (`documentation-engineer`, `DOC-OPS-001`).
10. `[standard+]` **Clore** — compte rendu avec les sources consultées (`feature-completion`).

## Skills sollicitées
| Taille | Skills |
|---|---|
| `standard` | `feature-architect`, `test-engineer`, `documentation-engineer`, `feature-completion` |
| `complex` | `requirements-engineer`, `feature-architect`, `test-engineer`, `documentation-engineer`, `feature-completion` |

Plus la skill technologique de la technologie modernisée. Audits recommandés : `code-review` ; `architecture-review`
pour `complex`.

Angles de challenge (`engineering-challenge`) : `standard` : `architecture`, `technical-debt` ; `complex` :
`architecture`, `technical-debt`, `tests`. S'y ajoutent ceux des signaux.

## Validations
- Comportement des parcours critiques préservé (tests de caractérisation verts avant et après).
- Version cible prise en charge par le pack technologique (`engstd detect`) ou écart signalé.
- Aucune dépendance mise à jour au-delà de ce que la migration exige.

## Livrables
- Code migré, tests, ADR, documentation de la procédure et du retour arrière, compte rendu.

## Conditions de sortie
`READY_FOR_REVIEW` si chaque étape prévue est terminée et vérifiée et que le retour arrière est décrit. Une migration
partielle est `INCOMPLETE`, avec l'état de coexistence exact.

## Intervention humaine
- Valider la stratégie et l'ADR avant de migrer.
- Toute mise à jour majeure de dépendance ou de plateforme : accord explicite ; aucune mise à jour automatique.
