# Préparation à la mise en production (release readiness)

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : tous les contrôles applicables
(`engstd report --kind release-readiness`). Le verdict exige en plus une validation humaine `release_approver`
enregistrée dans `engineering-framework/project/approvals.yml` ; une validation refusée donne `NO_GO`.

## Identifier ce qui est livré
Commit ou tag exact et identité de l'artefact (empreinte de l'image ou du paquet). Le rapport du quality gate repris
avec `--gate-result` doit porter sur ce commit ; le moteur signale un écart.

## Preuves attendues
| Sujet | Contrôles |
|---|---|
| Build reproductible, provenance, SBOM | `CQ-BUILD-001`, `DSO-PROV-001`, `DSO-SBOM-001` |
| Tests unitaires, d'intégration, de bout en bout, migrations | `TST-UNIT-001`, `TST-INT-001`, `TST-E2E-001`, `TST-MIG-001` |
| Analyses statiques, dépendances, secrets, conteneurs | `DSO-SAST-001`, `DSO-SCA-001`, `SEC-SECRET-001`, `DSO-CONTAINER-001` |
| Aucun finding critique ou élevé ouvert sans exception active | décision du moteur ; `DSO-EXC-001` |
| Configuration d'exécution durcie, endpoints de debug fermés | `SEC-CONF-001`, `SPRING-SEC-003`, `REL-CONF-001` |
| TLS, en-têtes, CORS, cookies vérifiés sur l'environnement déployé | `SEC-TLS-001`, `SEC-HDR-001`, `SEC-CORS-001`, `SEC-COOKIE-001` |
| Sauvegarde, restauration, retour arrière répétés | `REL-BACKUP-001`, `REL-ROLLBACK-001` |
| Observabilité, alertes, procédures d'exploitation | `OBS-METRIC-001`, `OBS-PROTECT-001`, `OBS-RUNBOOK-001`, `REL-HEALTH-001` |
| Performance au regard des objectifs | `PERF-SLO-001`, `PERF-LOAD-001` |
| Documentation d'exploitation | `DOC-OPS-001` |

## Décision
Le moteur calcule le verdict ; une validation humaine ne lève aucun blocage (un `NO_GO` reste `NO_GO`, seule une
exception de risque enregistrée rend un blocage conditionnel). Un pipeline vert n'est pas une autorisation de mise en
production.
