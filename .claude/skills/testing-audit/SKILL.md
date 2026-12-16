---
name: testing-audit
description: Audit indépendant de la stratégie et de la qualité des tests (testing audit, test quality) — exécution, assertions, déterminisme, cas négatifs, matrice d'autorisation, intégration, migrations, bout en bout, non-régression, couverture — avec rapport et verdict calculé.
---

# Audit des tests

L'objectif est de savoir ce que les tests prouvent réellement, pas de compter des lignes couvertes. Lire d'abord
`engineering-framework/core/audits/README.md` (règles communes) et
`engineering-framework/core/audits/testing-audit.md` (procédure et contrôles).

## Règles
- Ne modifier, ne supprimer ni ne désactiver aucun test, même pour le faire passer. Seuls fichiers écrits : sous
  `audits/`.
- Un test qui n'a pas pu s'exécuter est `NOT_RUN`, jamais `PASS`. Un pourcentage de couverture ne prouve à lui seul
  aucun contrôle.

## Étapes
1. Lire le profil ; `python3 engineering-framework/tools/engstd.py controls --explain --domain testing`.
2. `… gate` : exécute les tests détectés (Maven, Gradle, scripts npm). Lire les journaux
   `audits/<…>-quality-gate/checks/<check>/output.log` pour les tests ignorés ou instables.
3. Examiner un échantillon représentatif : assertions réelles, mocks qui ne testent qu'eux-mêmes, dépendances à
   l'heure, à l'ordre ou au réseau, cas négatifs et limites, matrice de refus d'autorisation
   (`engineering-framework/core/policies/security-policy.md`), tests d'intégration sur une persistance réaliste,
   migrations, parcours de bout en bout, tests de non-régression des corrections récentes, couverture et exclusions.
4. Consigner dans `audits/inputs/<AAAA-MM-JJ>-testing-audit/` : `evaluations.yml`, `findings.yml` (citer les tests
   par classe et méthode, ou fichier et `describe`/`it` ; un comportement critique non testé est décrit précisément).
5. Rapport :
   ```bash
   python3 engineering-framework/tools/engstd.py report --kind testing-audit \
     --gate-result audits/<…>-quality-gate/report.json \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml --scope "…"
   ```

## Restitution
Verdict calculé, ce que les tests prouvent et ne prouvent pas, lacunes les plus risquées, tests à ajouter en priorité,
chemin du rapport. Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans accord,
rapport manuel selon `engineering-framework/core/templates/audit-report.md` avec la limite « moteur engstd non
exécuté ». Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en
français.
