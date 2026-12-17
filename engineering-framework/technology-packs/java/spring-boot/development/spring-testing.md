# Guide des tests Spring

Écrire les tests d'un backend Spring Boot. Méthode générale (niveaux, cas négatifs, non-régression, rapport) :
`core/development/guides/testing.md`.

## Versions
- **Mocks de beans** : `@MockitoBean` et `@MockitoSpyBean` viennent de Spring Framework (6.2 et plus). Les annotations
  `@MockBean` et `@SpyBean` de Spring Boot sont retirées en 4.0 (guide de migration) : ne pas en ajouter dans un projet
  qui dispose déjà des annotations de Spring Framework.
- **Starters de test modulaires en 4.x** : `@WithMockUser` et `@WithUserDetails` exigent
  `spring-boot-starter-security-test` ; la plupart des technologies ont leur starter de test.
- **AssertJ** : `MockMvcTester` enveloppe `MockMvc` avec AssertJ ; l'utiliser si la version du projet le fournit et si
  les tests voisins l'utilisent, sinon garder `MockMvc`.
- **Version inconnue** : suivre les tests existants du module ; ne pas introduire une API de test plus récente que
  celle du projet.

## Choisir le niveau
| Besoin | Outil | Contrôles |
|---|---|---|
| règle métier, calcul, invariant | test unitaire sans contexte Spring | `TST-UNIT-001` |
| contrôleur : mapping, validation, erreurs, sécurité web | `@WebMvcTest` (services simulés) | `TST-NEG-001`, `SPRING-TEST-001` |
| dépôt, requête, mapping JPA | `@DataJpaTest` avec le moteur de base réel | `TST-INT-001` |
| sérialisation JSON | `@JsonTest` | `ARC-CONTRACT-001` |
| client HTTP sortant | `@RestClientTest` (`MockRestServiceServer`) | `REL-TIMEOUT-001` |
| configuration, chaîne de sécurité complète, migrations | `@SpringBootTest` | `TST-INT-001`, `TST-MIG-001` |

Le niveau le plus bas qui prouve le comportement est le bon : un test `@SpringBootTest` pour une règle métier est lent
et fragile.

## Sécurité
- Pour chaque endpoint protégé : anonyme (401), mauvais rôle (403), mauvais propriétaire et autre tenant (refus selon
  la convention du projet), plus le cas autorisé (`SPRING-TEST-001`, `TST-AUTHZ-001`).
- Utilisateurs simulés : `@WithMockUser`, post-processeurs `user()` et `jwt()` de `spring-security-test` ; autorités
  explicites avec `jwt().authorities(…)`.
- `jwt()` construit directement l'authentification, sans passer par le décodeur : il ne teste pas la validation des
  jetons. Tester séparément le `JwtDecoder` du projet avec des jetons expiré, mal signé, d'un autre émetteur et d'une
  autre audience (`SPRING-SEC-006`).
- CSRF : avec la protection active, une requête modifiante sans jeton est refusée ; le post-processeur `csrf()` sert
  au cas autorisé (`SPRING-SEC-004`).

## Persistance et migrations
- Tester les requêtes et les migrations sur le même moteur que la production, avec Testcontainers et
  `@ServiceConnection`, plutôt que sur une base embarquée d'un autre moteur (`TST-INT-001`, `TST-MIG-001`).
- Conteneurs : l'extension JUnit (`@Testcontainers`, `@Container` sur un champ statique) arrête le conteneur à la fin
  de la classe, ce qui peut casser un contexte Spring mis en cache ; la documentation Spring Boot recommande alors de
  déclarer les conteneurs comme beans ou par `@ImportTestcontainers`.
- Un test `@Transactional` est annulé en fin de méthode ; avec `webEnvironment = RANDOM_PORT` ou `DEFINED_PORT`, la
  transaction côté serveur ne l'est pas : nettoyer les données explicitement.
- Les contraintes et les erreurs d'écriture n'apparaissent qu'au `flush` : appeler `flush()` dans un test JPA qui
  vérifie une contrainte, sinon l'annulation de fin de test la masque.
- Migration : appliquée sur une base vide et depuis la version précédente du schéma ; vérifier les données migrées,
  pas seulement l'absence d'erreur.

## Fiabilité des tests
- Déterministes : `Clock` injecté, aucun `Thread.sleep`, attente bornée d'une condition pour l'asynchrone, aucun ordre
  d'exécution supposé, aucune donnée partagée mutable (`TST-QUAL-001`).
- Chaque configuration de contexte différente (mocks, propriétés) crée un nouveau contexte Spring : regrouper les
  configurations pour garder la suite rapide.
- Une correction d'anomalie s'accompagne d'un test qui échoue sans elle (`TST-REG-001`).
- Ne jamais désactiver, supprimer ni affaiblir un test en échec pour obtenir un build vert.

## Exécuter et rapporter
- `./mvnw verify` ou `./gradlew build` (ou la commande ciblée du module), puis
  `python3 engineering-framework/tools/engstd.py gate --only 'java.*'`.
- Des tests Testcontainers ignorés faute de Docker ne sont pas réussis : ils sont `NOT_RUN` dans le compte rendu.
- Rapporter les commandes exactes, le nombre de tests exécutés, en échec et ignorés.

## Sources
Consultées le 2026-12-06.
- Spring Boot, *Testing Spring Boot Applications* et *Testcontainers* :
  https://docs.spring.io/spring-boot/reference/testing/spring-boot-applications.html,
  https://docs.spring.io/spring-boot/reference/testing/testcontainers.html
- Spring Boot 4.0, guide de migration : https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide
- Spring Framework, `@MockitoBean` et MockMvc avec AssertJ :
  https://docs.spring.io/spring-framework/reference/testing/annotations/integration-spring/annotation-mockitobean.html,
  https://docs.spring.io/spring-framework/reference/testing/mockmvc/assertj.html
- Spring Security, tests MockMvc avec OAuth 2.0 : https://docs.spring.io/spring-security/reference/servlet/test/mockmvc/oauth2.html
- OWASP Cheat Sheet Series : `Authorization_Testing_Automation_Cheat_Sheet`.
