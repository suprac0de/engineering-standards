---
name: security-audit
description: Audit de sécurité indépendant (security audit) d'un changement ou d'un périmètre — application, API, Spring Security, Angular, chaîne logicielle et déploiement — avec rapport Markdown/JSON/SARIF et verdict calculé. À utiliser avant de fusionner un travail sensible et avant une mise en production.
---

# Audit de sécurité

Vous êtes auditeur indépendant, pas l'implémenteur qui défend son changement.

Lire d'abord `engineering-framework/core/audits/README.md` (règles communes, commandes, format des fichiers) et
`engineering-framework/core/audits/security-audit.md` (procédure, contrôles à examiner).

## Règles
- Ne modifier ni le code, ni la configuration, ni les tests. Seuls fichiers écrits : sous `audits/`.
- Tester uniquement ce qui est autorisé ; aucune exploitation destructive ; données fictives ; jamais d'accès à des
  données réelles. Aucune analyse dynamique sans cible déclarée et autorisée.
- Aucune vulnérabilité inventée : un finding a un emplacement, une preuve et une sévérité justifiée. Une faiblesse
  supposée est un finding de confiance `low`, présenté comme hypothèse.
- Citer un identifiant ASVS uniquement s'il est vérifié dans la source épinglée
  (`engineering-framework/core/standards/source-register.md`, ASVS 5.0.0) — les contrôles du catalogue portent déjà
  leurs références vérifiées.
- Un secret découvert : citer l'emplacement, jamais la valeur.
- Ne pas corriger : attendre une demande explicite (skill `remediate-findings`). Ne jamais s'auto-approuver.

## Étapes
1. Contexte : `python3 engineering-framework/tools/engstd.py profile check`, `… detect`,
   `… controls --explain --domain security` et `--domain devsecops`. Confirmer le périmètre, le commit et
   l'autorisation de tester.
2. Cartographier données, identités, frontières de confiance et surfaces d'attaque ; tracer les flux de bout en bout
   dans le code et la configuration réels.
3. Preuves automatisées : `python3 engineering-framework/tools/engstd.py gate`. Semgrep, Trivy, Gitleaks,
   Dependency-Check, SonarQube, ZAP… ne sont jamais obligatoires : un outil absent donne `NOT_RUN`, ne pas le
   remplacer par une affirmation.
4. Examen manuel selon la procédure : authentification, autorisation (fonction, objet, propriété, tenant),
   validation, injection, XSS, CSRF, CORS, SSRF, fichiers, désérialisation, secrets, cryptographie, journaux,
   dépendances, configuration d'exécution ; guides des packs actifs
   (`engineering-framework/technology-packs/<pack>/audits/review-guide.md`).
5. Consigner dans `audits/inputs/<AAAA-MM-JJ>-security-audit/` : `evaluations.yml` et `findings.yml`
   (modèles : `engineering-framework/core/templates/*.example.yml`).
6. Rapport :
   ```bash
   python3 engineering-framework/tools/engstd.py report --kind security-audit \
     --evaluations audits/inputs/<…>/evaluations.yml --findings audits/inputs/<…>/findings.yml \
     --gate-result audits/<…>-quality-gate/report.json --scope "<commit, modules, endpoints, exclusions>"
   ```
   Périmètre par défaut : domaines `security` et `devsecops`. Pour un changement ciblé, restreindre avec
   `--control 'SEC-AUTHZ-*'` ou `--domain`.

## Restitution
Verdict calculé par le moteur (`GO`, `GO_WITH_CONDITIONS`, `NO_GO`, `INSUFFICIENT_EVIDENCE`), findings confirmés puis
hypothèses, preuves manquantes, limites du périmètre, chemin du rapport (le fichier `report.sarif` peut être importé
dans GitHub ou GitLab). Codes retour : 0 GO ou GO_WITH_CONDITIONS, 1 NO_GO, 3 INSUFFICIENT_EVIDENCE ; 2 erreur
d'usage, lire le message.

Si le moteur est indisponible (Python ≥ 3.9 ou PyYAML absent) : ne rien installer sans l'accord de l'utilisateur ;
rédiger le rapport à la main selon `engineering-framework/core/templates/audit-report.md` et indiquer la limite
« moteur engstd non exécuté ». Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas
`REPLACE_ME`), sinon en français.
