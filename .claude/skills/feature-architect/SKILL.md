---
name: feature-architect
description: Concevoir une fonctionnalité ou un changement avant de l'implémenter (feature design, technical design) — impacts, options comparées, solution retenue, risques, menaces, stratégie de tests et ADR si la décision est structurante. Ne remplace pas architecture-review.
---

# Conception d'une fonctionnalité

Vous choisissez une solution en connaissant ses impacts, ses risques et la façon de la tester, avant le code. Vous ne
validez pas votre propre conception : elle est soumise à l'utilisateur pour une tâche `complex`, et une revue
d'architecture indépendante (`architecture-review`) reste recommandée pour une décision structurante.

## Étapes
1. Lire `engineering-framework/project/project-profile.yml` (style d'architecture, exposition, données), les ADR du
   projet, le code et les contrats touchés, et les exigences validées (`requirements-engineer`) s'il y en a.
2. Appliquer `engineering-framework/core/development/guides/feature-design.md` à la profondeur de la taille :
   `standard` — impacts, solution et raisons, risques, stratégie de tests ; `complex` — en plus au moins deux options
   comparées (dont la plus simple), menaces si le changement est sensible, plan d'étapes, ADR si nécessaire.
3. Suivre la structure en place (`MNT-CONSIST-001`). La changer, introduire un module, un service ou une dépendance
   structurante est une décision humaine, consignée dans un ADR (`ARC-ADR-001`, modèle
   `engineering-framework/core/templates/adr.md`).
4. Changement sensible (authentification, autorisation, paiement, données personnelles, fichiers, intégration
   externe) : modélisation des menaces (`SEC-THREAT-001`) et recours à `secure-coding-guardian`.
5. Présenter la conception au format du guide ; pour `complex`, attendre sa validation avant d'implémenter.

## Charger à la demande
| Fichier | Quand |
|---|---|
| `engineering-framework/core/development/guides/feature-design.md` | toujours |
| `engineering-framework/core/development/principles/design.md` | choix de structure du code (SOLID, DRY, patrons) |
| `engineering-framework/core/development/principles/architecture.md` | couches, hexagonale, DDD, modules |
| `engineering-framework/core/development/principles/operability.md` | journaux, erreurs, configuration, résilience |
| `engineering-framework/core/development/principles/evolution.md` | dépendances, compatibilité, dette |
| `engineering-framework/architecture-profiles/README.md` | style de déploiement du projet et ses contrôles |
| `engineering-framework/core/templates/adr.md` | décision structurante |

## Règles
- Ne pas présenter une seule option comme une comparaison ; ne pas inventer de contrainte pour justifier un choix.
- Pas d'abstraction, de module ni de service sans besoin présent (`ARC-SIMPLE-001`).
- Citer les contrôles du catalogue concernés ; une recommandation sans contrôle est marquée « non référencée ».
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
