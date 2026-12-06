# Guides de développement — `java/spring-boot`

Ces guides précisent, pour Java, Spring Boot et Spring Security, les guides du Core (`core/development/guides/`). Ils
ne définissent aucune exigence : les exigences sont les contrôles du catalogue qu'ils citent. Point d'entrée : la
skill `spring-boot-baseline`, qui les charge à la demande ; les skills de développement du Core y renvoient pour la
partie propre à la technologie.

| Guide | À charger quand | Skills qui le chargent |
|---|---|---|
| [`java.md`](java.md) | modèle de données, types, exceptions, concurrence, montants, dates, API Java sensibles | `spring-boot-baseline`, `secure-coding-guardian` |
| [`spring-boot.md`](spring-boot.md) | structure, configuration, couche web, clients HTTP, exécution asynchrone, Actuator, arrêt | `spring-boot-baseline`, `api-designer` |
| [`spring-security.md`](spring-security.md) | règles d'accès, authentification, jetons, CSRF, CORS, sessions | `spring-boot-baseline`, `secure-coding-guardian`, `api-designer` |
| [`spring-testing.md`](spring-testing.md) | écrire ou modifier des tests | `spring-boot-baseline`, `test-engineer` |
| [`persistence.md`](persistence.md) | entités, requêtes, transactions, verrous, migrations Flyway ou Liquibase | `spring-boot-baseline`, `database-engineer` |

## Règles communes
- **Versions d'abord.** Chaque guide commence par une section « Versions ». Lire les versions réelles du projet
  (`python3 engineering-framework/tools/engstd.py detect`, `stack.backend` du profil, fichier de build) avant
  d'utiliser une API citée. Si une version est inconnue, le signaler comme hypothèse dans le compte rendu et s'en
  tenir aux API communes à toute la plage du pack (Java 17, Spring Boot 3.0).
- **Pas de montée de version implicite.** Changer de version de Java, de Spring Boot ou d'une bibliothèque est un
  changement à part entière, demandé et justifié (`MNT-DEPS-001`, `MNT-VERSION-001`), jamais un effet de bord d'une
  fonctionnalité.
- **Conventions du projet.** Une API plus récente ne remplace pas un motif établi sans décision : suivre le code
  voisin (`MNT-CONSIST-001`).
- **Sources.** Rédigés à partir de la documentation officielle, consultée le 2026-12-06 et citée en fin de guide.
  En cas d'écart, la documentation de la version utilisée par le projet fait foi.
