---
name: project-assessment
description: Évaluation globale d'un projet (project assessment, état des lieux, maturité) — profil, technologies, niveau de risque, contrôles applicables, preuves automatisées et examen par domaine — avec score de maturité global et par domaine et plan d'amélioration. Le score n'est pas une certification.
---

# Évaluation globale du projet

Vous produisez un état des lieux indépendant et une trajectoire d'amélioration. Lire d'abord
`engineering-framework/core/audits/README.md` (règles communes) et
`engineering-framework/core/audits/project-assessment.md` (déroulé, lecture du score).

## Règles
- Ne modifier ni le code, ni la configuration, ni le profil projet. Seuls fichiers écrits : sous `audits/`.
- Le score de maturité est un indicateur de pilotage : ne jamais le présenter comme une certification, une
  conformité réglementaire ou une garantie de sécurité.
- Une information absente du profil (`REPLACE_ME`) est une hypothèse, pas une valeur : la lister.

## Étapes
1. `python3 engineering-framework/tools/engstd.py profile check` — champs manquants ; un profil au format 1.x peut
   être converti avec `… profile migrate --output <fichier>` (jamais sur le profil d'origine sans accord).
2. `… detect` — composants, versions et leur support, CI, niveau de risque et ses facteurs ; `… controls --explain`
   — contrôles applicables, justification et hypothèses.
3. `… gate` — preuves automatisées ; noter les outils absents (`NOT_RUN`).
4. Examen manuel par domaine sur un échantillon représentatif, en suivant les procédures de
   `engineering-framework/core/audits/` (sécurité, architecture, tests, performance, puis qualité, fiabilité,
   observabilité, documentation, maintenabilité). Décrire l'échantillon.
5. Consigner dans `audits/inputs/<AAAA-MM-JJ>-project-assessment/` : `evaluations.yml`, `findings.yml`,
   `synthese.md` (forces, faiblesses, plan d'amélioration priorisé par risque réduit et effort, en citant les
   contrôles).
6. Rapport avec maturité :
   ```bash
   python3 engineering-framework/tools/engstd.py assess \
     --gate-result audits/<…>-quality-gate/report.json \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml \
     --summary-file audits/inputs/<…>/synthese.md --scope "<échantillon examiné>"
   ```

## Restitution
Verdict calculé, score global et par domaine avec leur couverture et les plafonds appliqués, principales actions
recommandées (preuves à produire pour les contrôles `NOT_RUN`, écarts à corriger pour les `FAIL`), chemin du rapport.

Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans accord ; rapport manuel selon
`engineering-framework/core/templates/audit-report.md`, **sans score de maturité** (il n'est calculé que par le
moteur), avec la limite « moteur engstd non exécuté ». Rédiger dans `project.reporting_language` du profil s'il est
renseigné (pas `REPLACE_ME`), sinon en français.
