# Matrice de risque des changements

Niveau minimal de revue indépendante selon le type de changement, et contrôles à évaluer au minimum dans la revue
(`engstd report --kind code-review` avec une évaluation par contrôle cité). Le niveau de risque du projet
(`engstd detect`) et la politique de gate s'appliquent en plus.

| Type de changement | Revue indépendante minimale | Contrôles à évaluer au minimum |
|---|---|---|
| Texte, style, libellé d'interface sans logique | Revue de code + tests frontend | `CQ-BUILD-001`, `NG-I18N-001`, `NG-A11Y-001` |
| Nouvelle fonctionnalité Angular ou consommation d'API | Revue de code + checklist frontend + tests de contrat d'API | `NG-SEC-001`, `NG-SEC-002`, `NG-STATE-001`, `ARC-CONTRACT-001`, `TST-NEG-001` |
| Nouvel endpoint ou DTO | Revue backend + validation + tests d'autorisation négatifs + tests d'API | `SEC-INPUT-001`, `SEC-AUTHZ-001`, `SEC-AUTHZ-002`, `SEC-AUTHZ-004`, `TST-AUTHZ-001`, `DOC-API-001` |
| Authentification, session, JWT, rôles | Audit de sécurité + revue des menaces + tests dédiés | `SEC-AUTHN-001`, `SEC-SESS-001`, `SEC-TOKEN-001`, `SEC-THREAT-001`, `SPRING-SEC-001`, `SPRING-SEC-006` |
| Multi-tenant, propriété des données | Audit de sécurité + tests inter-tenants | `SEC-AUTHZ-002`, `SEC-AUTHZ-003`, `TST-AUTHZ-001` |
| Schéma de base de données, migration | Revue architecture/données + test de migration + plan de restauration et de retour arrière | `TST-MIG-001`, `ARC-DATA-001`, `REL-BACKUP-001`, `REL-ROLLBACK-001` |
| Upload ou téléchargement de fichiers | Audit de sécurité : type, taille, stockage, autorisation, contenu | `SEC-FILE-001`, `SEC-AUTHZ-002`, `PERF-RES-001` |
| Paiement, flux financier | Modélisation des menaces + idempotence et concurrence + piste d'audit + tests de rapprochement | `SEC-BIZ-001`, `REL-IDEMP-001`, `CQ-MONEY-001`, `SEC-AUDIT-001`, `SEC-THREAT-001` |
| Intégration externe, webhook | Authentification ou signature + anti-rejeu + délais et tentatives + minimisation des données | `SEC-WEBHOOK-001`, `SEC-SSRF-001`, `REL-TIMEOUT-001`, `SEC-DATA-001` |
| Infrastructure, déploiement, secrets | Revue sécurité/configuration + préparation à la mise en production | `SEC-SECRET-002`, `SEC-CONF-001`, `DSO-IAC-001`, `DSO-CONTAINER-001`, `DSO-PIPE-001` |
| Nouveau service ou architecture événementielle | Revue d'architecture + revue des pannes distribuées et de l'observabilité | `ARC-SIMPLE-001`, `ARC-ADR-001`, `MSVC-JUSTIFY-001`, `MSVC-RESIL-001`, `MSVC-MSG-001`, `MSVC-TRACE-001` |
| Code produit ou fortement assisté par une IA | Challenge IA ([ai-code-challenge.md](ai-code-challenge.md)) en plus de la revue du type de changement | selon le type de changement |

Les contrôles d'un pack ou d'un profil ne s'appliquent que si ce pack ou ce profil est actif (`engstd controls`).
