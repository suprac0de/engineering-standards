# Checklist de mise en production

Critères de sortie vérifiés avant une mise en production, par exemple avec `/release-readiness`. Chaque case renvoie
aux contrôles du catalogue qui la définissent. Une case cochée exige une preuve (commande exécutée, rapport, URL,
approbation) ; ce qui n'a pas été vérifié reste non coché et figure comme `NOT_RUN` dans le rapport.

- [ ] Commit, version, artefact et environnement confirmés (`DSO-PROV-001`).
- [ ] Build, tests, lint et analyse statique réussis (`CQ-BUILD-001`, `TST-UNIT-001`, `CQ-LINT-001`,
      `DSO-SAST-001`).
- [ ] Analyses des dépendances (SCA), des secrets, des conteneurs et de l'IaC revues (`DSO-SCA-001`,
      `SEC-SECRET-001`, `DSO-CONTAINER-001`, `DSO-IAC-001`).
- [ ] Aucun finding de sécurité critique ou élevé non résolu sans exception autorisée et non expirée
      (`DSO-EXC-001`).
- [ ] Tests d'autorisation négatifs réussis, y compris entre utilisateurs et entre tenants (`TST-AUTHZ-001`).
- [ ] Configuration et secrets chargés depuis une source d'exécution approuvée (`REL-CONF-001`, `SEC-SECRET-002`).
- [ ] Mode debug, identifiants de développement et endpoints de gestion inutiles désactivés (`SEC-CONF-001`).
- [ ] TLS, cookies, CORS, CSP et en-têtes de sécurité vérifiés sur l'endpoint déployé (`SEC-TLS-001`,
      `SEC-COOKIE-001`, `SEC-CORS-001`, `SEC-HDR-001`, `DSO-DAST-001`).
- [ ] Migrations et compatibilité des données validées (`TST-MIG-001`).
- [ ] Restauration des sauvegardes et plan de retour arrière vérifiés (`REL-BACKUP-001`, `REL-ROLLBACK-001`).
- [ ] Supervision, alertes, journaux et procédures d'exploitation prêts (`OBS-METRIC-001`, `OBS-LOG-001`,
      `OBS-RUNBOOK-001`).
- [ ] Performance et capacité conformes aux objectifs du projet (`PERF-SLO-001`, `PERF-LOAD-001`).
- [ ] Approbations métier, technique et de mise en production enregistrées (`DSO-REVIEW-001` ; fichier
      `project/approvals.yml`).
