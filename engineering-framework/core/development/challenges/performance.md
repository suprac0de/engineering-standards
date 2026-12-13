# Angle — Performance

Questionne le coût du changement en temps, en ressources et en latence. Règles communes et format des observations :
[README.md](README.md). Pas d'optimisation prématurée : une observation repose sur une mesure ou sur un risque
crédible (volume connu, taille contrôlée par l'utilisateur, chemin fréquent). Pour un objectif de performance
critique, recommander `performance-audit` en fin de tâche.

## Questions
1. **Requêtes coûteuses** — parcours complets de tables volumineuses, index absents pour les filtres et tris
   utilisés, résultats non bornés, requêtes de comptage lourdes.
2. **Accès répétitifs** — requêtes N+1, appels réseau ou en base dans une boucle, données relues plusieurs fois pour
   une même opération.
3. **Traitements inutiles** — recalculs, chargement d'objets complets pour un seul champ, sérialisations ou
   conversions superflues.
4. **Concurrence** — verrous ou transactions tenus pendant un appel réseau, conditions de course sur un invariant,
   pools ou exécuteurs non bornés.
5. **Mémoire** — fichier, table ou réponse chargé entièrement en mémoire, collections ou caches sans limite,
   abonnements jamais libérés.
6. **Latence** — chaînes d'appels synchrones, appels externes sans délai, nouvelles tentatives qui amplifient une
   panne.
7. **Rendu frontend** — taille du bundle, chargement différé, listes longues non paginées ou virtualisées, détection
   des changements déclenchée trop souvent.

## Preuves à examiner
- Le diff et les requêtes qu'il émet (journal SQL de développement, plan d'exécution si disponible).
- Les volumes et objectifs : profil du projet, exigences non fonctionnelles, mesures existantes. Sans volume connu,
  l'observation est une hypothèse (confiance `low`).
- La configuration des pools, délais et budgets de build.

## Contrôles liés
| Question | Contrôles |
|---|---|
| 1, 2 | `PERF-DB-001` |
| 3 | `PERF-MEASURE-001` |
| 4 | `PERF-RES-001`, `REL-IDEMP-001`, `SPRING-TX-001` |
| 5 | `PERF-RES-001` |
| 6 | `REL-TIMEOUT-001`, `PERF-SLO-001` |
| 7 | `PERF-FE-001`, `NG-PERF-001` |

## Sévérité indicative
- `critical` : opération non bornée sur une taille contrôlée par l'utilisateur, capable d'épuiser la mémoire ou la
  base en production.
- `high` : N+1 ou parcours complet sur une table de volume connu important, sur un chemin fréquent ; appel externe
  sans délai dans le traitement d'une requête.
- `medium` : inefficacité réelle sur un chemin à volume modéré ; ressource non bornée sans exposition directe.
- `low` : gain mesurable mais faible.

## Ne pas signaler
- Une micro-optimisation sans mesure ni risque crédible.
- Le remplacement d'un code lisible par un code plus rapide sans besoin démontré.
- Une hypothèse de volume présentée comme un fait : la formuler comme hypothèse, avec la mesure qui la trancherait.
