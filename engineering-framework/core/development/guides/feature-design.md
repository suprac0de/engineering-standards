# Guide — Conception d'une fonctionnalité

Méthode de la skill `feature-architect`. Objectif : choisir une solution en connaissant ses impacts, ses risques et la
façon de la tester, avant d'écrire le code. Principes de référence : `core/development/principles/`.

## Profondeur selon la taille
| Taille | Attendu |
|---|---|
| `small` | pas de conception écrite ; respecter la structure existante |
| `standard` | impacts, solution retenue et pourquoi, risques, stratégie de tests |
| `complex` | en plus : au moins deux options comparées, modélisation des menaces si le changement est sensible, plan d'étapes, ADR si la décision est structurante |

## Démarche
1. **Cartographier l'existant** — composants, modules et couches touchés ; contrats (API, événements, schéma) ;
   conventions et ADR en vigueur ; style d'architecture du profil (`architecture.style`).
2. **Analyser les impacts** — code, données (migration, volume), contrats et consommateurs, sécurité (frontières de
   confiance, autorisation, données sensibles), performance, exploitation (configuration, déploiement), tests.
3. **Comparer les options** (`complex`) — dont la plus simple qui répond au besoin. Critères : adéquation au besoin,
   cohérence avec l'existant, risque, réversibilité, coût de test et d'exploitation. Ne pas présenter une seule option
   comme une comparaison.
4. **Choisir et justifier** — option retenue, compromis acceptés, conditions qui feraient changer d'avis.
5. **Menaces** (changement sensible : authentification, autorisation, paiement, données personnelles, intégration
   externe) — actifs, acteurs, points d'entrée, abus possibles, parades (`SEC-THREAT-001`).
6. **Stratégie de tests** — quels niveaux (unitaire, intégration, API, bout en bout), quels cas négatifs et refus
   d'accès, quelles données de test.
7. **Plan d'étapes** (`complex`) — incréments livrables, chacun vérifiable ; retour arrière.
8. **ADR** — si la décision touche authentification, propriété des données, persistance, messagerie, cache,
   versionnement d'API, déploiement ou style d'architecture (`ARC-ADR-001`), avec `core/templates/adr.md`.

## Sortie
```text
Contexte et impacts : …
Options : A — … ; B — … (complex)
Décision : <option> parce que … ; compromis : …
Risques : <risque> — <parade>
Menaces : … (si changement sensible)
Stratégie de tests : …
Plan : 1. … 2. … (complex)
ADR : <à créer : titre> | aucun (raison)
```

## Règles
- La structure en place prime ; la changer est une décision (ADR) validée par un humain.
- Pas d'abstraction, de module ou de service sans besoin présent (`ARC-SIMPLE-001`, `MSVC-JUSTIFY-001`).
- Une nouvelle dépendance structurante (framework, base de données, courtier de messages) est une décision humaine.
- La conception ne vaut pas validation : elle est soumise à l'utilisateur pour `complex`, puis challengée.

## Contrôles liés
`ARC-LAYER-001`, `ARC-BOUND-001`, `ARC-DATA-001`, `ARC-CONTRACT-001`, `ARC-ADR-001`, `ARC-SIMPLE-001`,
`ARC-DESIGN-001`, `SEC-THREAT-001`, `REL-ROLLBACK-001`.
