# Audit de sécurité

Règles communes et commandes : [README.md](README.md). Périmètre du moteur : domaines `security` et `devsecops`
(contrôles du Core, des packs actifs et du profil d'architecture). Référentiel : OWASP ASVS 5.0.0 et les sources
épinglées dans `core/standards/source-register.md`.

## Cadrer
Consigner dans `--scope` : commit ou branche, modules, endpoints, classes de données, rôles, frontières de confiance,
profil de déploiement et exclusions. `engstd controls --explain --domain security` donne les contrôles applicables
et les hypothèses retenues (une information inconnue du profil retient le contrôle).

## Examiner
1. Actifs, acteurs, points d'entrée, frontières de confiance, cas d'abus (`SEC-THREAT-001`, `SEC-DATA-002`,
   `DOC-SEC-001`).
2. Authentification, sessions et jetons (`SEC-AUTHN-001`, `SEC-AUTHN-002`, `SEC-SESS-001`, `SEC-TOKEN-001`,
   `SEC-COOKIE-001` ; Spring : `SPRING-SEC-006`, `SPRING-SEC-007`).
3. Autorisation et isolation : fonction, objet, propriété, tenant, administration (`SEC-AUTHZ-001` à `SEC-AUTHZ-006`,
   `TST-AUTHZ-001` ; Spring : `SPRING-SEC-001`, `SPRING-SEC-002` ; Angular : `NG-SEC-002`).
4. Entrées et sorties : injection, XSS, CSRF, CORS, SSRF, fichiers, désérialisation (`SEC-INPUT-001`, `SEC-INJ-001`,
   `SEC-INJ-002`, `SEC-XSS-001`, `SEC-CSRF-001`, `SEC-CORS-001`, `SEC-SSRF-001`, `SEC-FILE-001`, `SEC-DESER-001`,
   `SEC-WEBHOOK-001` ; packs : `SPRING-SEC-004`, `SPRING-SEC-005`, `SPRING-SEC-008`, `NG-SEC-001`, `NG-SEC-004`).
5. Secrets, cryptographie, données sensibles (`SEC-SECRET-001`, `SEC-SECRET-002`, `SEC-CRYPTO-001`, `SEC-DATA-001`,
   `SEC-TLS-001`, `NG-SEC-003`).
6. Erreurs, journaux, configuration de production (`SEC-ERR-001`, `SEC-LOG-001`, `SEC-AUDIT-001`, `SEC-CONF-001`,
   `SEC-HDR-001`, `SPRING-SEC-003`, `SPRING-ERR-001`).
7. Chaîne logicielle : dépendances, SAST, secrets, conteneurs, IaC, pipeline, SBOM (`DSO-SCA-001`, `DSO-SAST-001`,
   `DSO-CONTAINER-001`, `DSO-IAC-001`, `DSO-PIPE-001`, `DSO-SBOM-001`, `DSO-PROV-001`). Les outils (Semgrep, Trivy,
   Gitleaks, Dependency-Check, SonarQube…) passent par `engstd gate` ; aucun n'est obligatoire, un outil absent donne
   `NOT_RUN`.
8. Analyse dynamique (`DSO-DAST-001`) : **uniquement** sur une cible déclarée et autorisée
   (`params.dast_target_url` dans `engineering-framework/project/quality-gates.yml`), jamais sur la production sans
   autorisation écrite.
9. Limitation de débit, logique métier à forte valeur (`SEC-RATE-001`, `SEC-BIZ-001`).

## Qualité d'un finding de sécurité
Actif touché, emplacement précis, préconditions, preuve, impact, justification de la sévérité, reproduction sûre,
correction, vérification. Une faiblesse supposée mais non démontrée est un finding de confiance `low`, présenté comme
une hypothèse à confirmer.

## Sécurité de l'audit
Tester uniquement ce qui est autorisé ; environnements et données non productifs ; pas d'exploitation destructive,
pas d'accès à des données réelles ; aucun secret découvert recopié dans un rapport (citer l'emplacement, jamais la
valeur — le moteur masque en plus les motifs connus).
