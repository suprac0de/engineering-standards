---
name: performance-audit
description: Audit de performance indépendant (performance audit) — objectifs mesurables, accès aux données, ressources bornées, budgets frontend, mesures et tests de charge — avec rapport et verdict calculé. Statique par défaut ; aucun test de charge sans autorisation.
---

# Audit de performance

Lire d'abord `engineering-framework/core/audits/README.md` (règles communes) et
`engineering-framework/core/audits/performance-audit.md` (procédure et contrôles).

## Règles
- Ne modifier ni le code, ni la configuration. Seuls fichiers écrits : sous `audits/`.
- Audit statique par défaut. Un test de charge n'est lancé que sur un environnement non productif, avec l'accord
  explicite de son responsable ; sinon `PERF-LOAD-001` reste `NOT_RUN`.
- Aucun chiffre (latence, débit, gain) sans mesure. Un problème probable mais non mesuré a une confiance `low` ou
  `medium`, et l'impact est décrit qualitativement.

## Étapes
1. Lire le profil (criticité, volumétrie, objectifs de performance) ; `python3 engineering-framework/tools/engstd.py
   controls --explain --domain performance`.
2. `… gate` : le build frontend vérifie les budgets configurés ; noter ce qui est `NOT_RUN`.
3. Examiner : objectifs mesurables, requêtes N+1 et chargements non bornés, pagination, index, transactions longues,
   pools et délais, tailles de lots, budgets et chargement différé côté frontend, optimisations fondées sur des
   mesures, résultats de tests de charge existants.
4. Consigner dans `audits/inputs/<AAAA-MM-JJ>-performance-audit/` : `evaluations.yml`, `findings.yml` (chaque
   finding cite l'emplacement et le mécanisme).
5. Rapport :
   ```bash
   python3 engineering-framework/tools/engstd.py report --kind performance-audit \
     --gate-result audits/<…>-quality-gate/report.json \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml --scope "…"
   ```

## Restitution
Verdict calculé, constats par gravité (mesurés puis supposés), mesures recommandées pour lever les incertitudes,
chemin du rapport. Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans accord,
rapport manuel selon `engineering-framework/core/templates/audit-report.md` avec la limite « moteur engstd non
exécuté ». Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en
français.
