# Politique de quality gate en CI

Ce que la chaîne d'intégration exécute, à quel moment, et les contrôles concernés. `engstd gate` exécute les checks
automatisés applicables au projet et calcule le verdict ; les modèles GitHub Actions et GitLab CI sont décrits dans
[`integrations/ci/README.md`](../../integrations/ci/README.md). Le pipeline lui-même est un composant à sécuriser
(`DSO-PIPE-001`) et doit s'exécuter à chaque changement (`DSO-CI-001`).

## Demande de fusion (pull request, merge request)
1. Formatage et lint (`CQ-FMT-001`, `CQ-LINT-001`).
2. Compilation et vérification de types (`CQ-BUILD-001`).
3. Tests unitaires (`TST-UNIT-001`).
4. Tests d'intégration pertinents (`TST-INT-001`).
5. Analyse statique de sécurité (`DSO-SAST-001`).
6. Analyse des dépendances et des secrets (`DSO-SCA-001`, `SEC-SECRET-001`).
7. Revue indépendante du code modifié ; revue de sécurité pour les changements sensibles (`DSO-REVIEW-001`).
8. Publication des rapports et des artefacts de test.

## Exécution planifiée (par exemple chaque nuit)
- Suite de tests complète.
- Analyse dynamique sur un déploiement de test autorisé (`DSO-DAST-001`).
- Analyse des conteneurs et de l'IaC (`DSO-CONTAINER-001`, `DSO-IAC-001`).
- Fraîcheur des dépendances et revue des vulnérabilités (`DSO-SCA-001`, `MNT-DEPS-001`).
- Tests de performance, de fumée ou de charge, des parcours critiques (`PERF-LOAD-001`).

## Mise en production
- Rejouer les checks critiques pour la mise en production sur le commit exact publié (`DSO-PROV-001`).
- Vérifier la provenance de l'artefact et la nomenclature logicielle (SBOM) quand l'outillage le permet
  (`DSO-PROV-001`, `DSO-SBOM-001`).
- Confirmer l'absence de finding critique ou élevé sans exception approuvée et non expirée (`DSO-EXC-001`).
- Approbation humaine et retour arrière prêt (`DSO-REVIEW-001`, `REL-ROLLBACK-001`) ; voir
  [`checklists/production.md`](../checklists/production.md).

Ce qui bloque, et ce qui exige une preuve, dépend de la politique de gate du projet (`policies/default.yml`,
`strict.yml`, `internal.yml` dans ce dossier, choisie par `quality.gate_policy` du profil).

Un pipeline est un contrôle, pas la preuve que le système est sûr. Consigner les versions des outils, les
exclusions, les décisions de faux positif et le périmètre de chaque analyse. Un check qui n'a pas pu s'exécuter est
`NOT_RUN`, jamais `PASS`.
