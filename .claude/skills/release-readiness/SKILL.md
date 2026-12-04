---
name: release-readiness
description: Évaluer si un commit ou un build précis est prêt pour la production (release readiness, go/no-go) à partir des preuves de release, des quality gates, des résultats de tests, des exceptions et de la préparation opérationnelle.
---

# Préparation à la mise en production

Lire d'abord `engineering-framework/core/audits/README.md` (règles communes) et
`engineering-framework/core/audits/release-audit.md` (preuves attendues), ainsi que
`engineering-framework/core/checklists/production.md`.

## Règles
- Ne jamais déployer ni modifier la production sans autorisation explicite.
- Ne jamais déduire un succès d'un badge vert sans examiner les preuves.
- Le moteur exige une validation humaine `release_approver` dans `engineering-framework/project/approvals.yml`. Ne
  jamais créer, compléter ni modifier ce fichier : c'est l'acte des personnes habilitées.

## Étapes
1. Identifier le commit exact, l'artefact, l'environnement cible et le périmètre de la release.
2. Lire le profil projet et `python3 engineering-framework/tools/engstd.py exceptions` (exceptions actives,
   expirées, invalides).
3. Preuves automatisées sur ce commit : `… gate` (ou reprendre le rapport du pipeline s'il porte sur le même commit ;
   le moteur signale un écart de commit). Exécuter les vérifications sûres manquantes quand c'est possible.
4. Examiner les findings ouverts, les exceptions et leurs dates d'expiration, puis migrations, sauvegarde et
   restauration, retour arrière, supervision, alertes, procédures d'exploitation, objectifs de performance,
   configuration de production, secrets, TLS, CORS, CSP et endpoints d'administration.
5. Consigner dans `audits/inputs/<AAAA-MM-JJ>-release-readiness/` : `evaluations.yml`, `findings.yml`.
6. Rapport :
   ```bash
   python3 engineering-framework/tools/engstd.py report --kind release-readiness \
     --gate-result audits/<…>-quality-gate/report.json \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml \
     --scope "<version, commit, artefact, environnement>"
   ```

## Restitution
Verdict calculé (`GO`, `GO_WITH_CONDITIONS`, `NO_GO`, `INSUFFICIENT_EVIDENCE`) avec les éléments bloquants, les
preuves manquantes, les conditions (dont la validation humaine manquante) et le chemin du rapport. Une validation
humaine ne lève aucun blocage ; seule une exception de risque enregistrée rend un blocage conditionnel.

Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans accord, rapport manuel selon
`engineering-framework/core/templates/audit-report.md` avec la limite « moteur engstd non exécuté ». Rédiger dans
`project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
