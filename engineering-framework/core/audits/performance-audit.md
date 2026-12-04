# Audit de performance

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : domaine `performance`.

Cet audit est **statique** par défaut : il lit le code, la configuration et les mesures existantes. Un test de charge
n'est lancé que sur un environnement autorisé et non productif, avec l'accord explicite de son responsable ; sinon
`PERF-LOAD-001` reste `NOT_RUN`. Aucune affirmation chiffrée (temps de réponse, débit) sans mesure.

## Examiner
1. **Objectifs** : existe-t-il des objectifs mesurables issus du besoin (latence, débit, volumétrie) ?
   (`PERF-SLO-001`). Sans objectif, les autres constats restent qualitatifs.
2. **Accès aux données** : requêtes N+1, chargements non bornés, absence de pagination, index manquants sur les
   critères de recherche, transactions longues (`PERF-DB-001`, `SPRING-TX-001`).
3. **Ressources bornées** : pools de connexions et de threads, délais des clients HTTP, tailles de lots, files
   (`PERF-RES-001`, `SPRING-OPS-001`, `REL-TIMEOUT-001`).
4. **Frontend** : budgets de build, chargement différé, taille des bundles, détection de changements
   (`PERF-FE-001`, `NG-PERF-001` ; le build Angular du gate vérifie les budgets configurés).
5. **Mesures** : les optimisations existantes ou proposées s'appuient-elles sur une mesure (profilage, métriques,
   plan d'exécution) ? (`PERF-MEASURE-001`, `OBS-METRIC-001`).
6. **Charge** : tests de charge réalistes pour les parcours critiques, résultats archivés (`PERF-LOAD-001`).
7. **Serverless** : limites d'exécution, de concurrence et de coût (`SLS-LIMITS-001`).

## Consigner
- Chaque finding cite l'emplacement et le mécanisme (« boucle sur `orders` appelant `findItems` : une requête par
  commande ») ; l'impact chiffré n'est donné que s'il est mesuré, sinon la confiance est `low` ou `medium`.
- Rapport : `engstd report --kind performance-audit …`.
