# Guide Spring Boot

Structure, configuration, couche web, appels sortants et exploitation d'une application Spring Boot. Sécurité :
[`spring-security.md`](spring-security.md) ; persistance : [`persistence.md`](persistence.md) ; tests :
[`spring-testing.md`](spring-testing.md).

## Versions
- **Plage du pack** : Spring Boot 3.0 ou plus récent, avant 5.0 (`pack.yml`). Version courante lors de la rédaction :
  4.2.0 (Spring Framework 7.1). Spring Boot publie une version mineure ou majeure en mai et en novembre ; une mineure
  est supportée au moins 12 mois, une majeure au moins 3 ans. Vérifier sur la page du projet que la branche utilisée
  est encore supportée (`MNT-VERSION-001`) ; ne jamais migrer sans demande.
- **Lire la version** : `spring-boot-starter-parent` (Maven), plugin `org.springframework.boot` (Gradle),
  `stack.backend.spring_boot_version` du profil. Une version héritée d'un BOM ou d'un catalogue Gradle n'est pas lue
  par `engstd detect` : la chercher dans le fichier de build.
- **Différences entre 3.x et 4.x** qui changent le code à écrire (guide de migration et notes de version 4.0) :

| Sujet | Spring Boot 3.x | Spring Boot 4.x |
|---|---|---|
| Spring Framework, Jakarta EE | 6.x (3.5 : 6.2), Servlet 6.0 | 7.x, Jakarta EE 11, Servlet 6.1 |
| Spring Security | 6.x | 7.x |
| JSON | Jackson 2 (`com.fasterxml.jackson`) | Jackson 3 par défaut (`tools.jackson`, sauf les annotations) ; `@JacksonComponent`, `@JacksonMixin` ; définir un bean `JsonMapper`, pas `ObjectMapper` |
| Starters | `spring-boot-starter-web` | modulaires : `spring-boot-starter-webmvc`, `spring-boot-starter-flyway`, `spring-boot-starter-liquibase`, starters de test dédiés (`spring-boot-starter-security-test`…) |
| Serveur embarqué | Tomcat, Jetty, Undertow | Tomcat, Jetty (Undertow retiré) |
| Nullabilité | `org.springframework.lang` | JSpecify (`@NullMarked`, `@Nullable`) |
| Nouvelles tentatives | Spring Retry (dépendance gérée) | `@Retryable` et `@ConcurrencyLimit` de Spring Framework 7 ; Spring Retry n'est plus géré |
| Versionnement d'API | à la charge de l'application | intégré (`spring.mvc.apiversion.*`) |
| Clients HTTP déclaratifs | `@HttpExchange` sans configuration automatique | « HTTP Service Clients » configurés automatiquement |

- **Version inconnue** : n'utiliser que des API présentes en 3.0 et le signaler. Une migration 3.x vers 4.x est une
  tâche à part entière (workflow de modernisation), pas un changement glissé dans une fonctionnalité ; le module
  `spring-boot-properties-migrator` signale les propriétés renommées pendant la migration.

## Structure et injection
- Placer le code selon le style d'architecture du projet (`architecture-profiles/`) et les couches décrites par la
  skill `spring-boot-baseline` (`ARC-LAYER-001`, `ARC-BOUND-001`).
- Injection par constructeur unique et champs `final` ; pas d'injection par champ. Le domaine ne dépend pas de Spring
  quand c'est praticable.
- Pas de logique métier dans un contrôleur, un `@ControllerAdvice`, un écouteur d'événement ou un filtre.

## Configuration
- Configuration structurée dans des classes ou des `record` annotés `@ConfigurationProperties`, validées avec
  `@Validated` et les contraintes `jakarta.validation` : une valeur invalide fait échouer le démarrage
  (`REL-CONF-001`). Pas de `@Value` dispersés pour un même groupe de propriétés.
- Secrets fournis par l'environnement ou le gestionnaire de secrets du projet, jamais dans `application.yml` versionné
  ni dans un profil de test copié en production (`SEC-SECRET-001`, `SEC-SECRET-002`).
- Valeurs de production durcies explicitement, sans compter sur une valeur par défaut de développement
  (`SEC-CONF-001`).

## Couche web (Spring MVC)
- Requêtes et réponses en DTO (souvent des `record`), jamais d'entité liée à la requête : évite l'affectation de masse
  et découple l'API de la base (`SEC-AUTHZ-004`, `ARC-CONTRACT-001`).
- `@Valid` sur le corps et contraintes sur les DTO ; validation des paramètres de chemin et de requête ; tailles et
  bornes explicites (`SEC-INPUT-001`).
- Un seul modèle d'erreur, produit par un gestionnaire global (`@RestControllerAdvice`). Si le projet utilise Problem
  Details (RFC 9457), le support de Spring s'active avec `spring.mvc.problemdetails.enabled=true` ; ne pas introduire
  un second format (`SPRING-ERR-001`, `SEC-ERR-001`).
- Pagination bornée côté serveur (taille maximale), jamais de liste complète non bornée (`PERF-DB-001`).
- Versionnement d'API : réutiliser le mécanisme du projet ; en 4.x, le support intégré plutôt qu'un mécanisme maison.

## Appels sortants
- Client synchrone : `RestClient` est recommandé par la documentation Spring Boot pour une application non réactive ;
  `WebClient` pour une application WebFlux. Conserver le client déjà utilisé par le module (`MNT-CONSIST-001`).
- Délais de connexion et de lecture explicites (`REL-TIMEOUT-001`, `SPRING-OPS-001`) : en 4.x par
  `spring.http.clients.connect-timeout` et `spring.http.clients.read-timeout`, ou par service client ; les noms de
  propriétés varient selon la version, vérifier la page « Calling REST Services » de la version du projet.
- URL de base issue de la configuration, jamais d'une entrée utilisateur sans liste autorisée (`SEC-SSRF-001`).
- Nouvelles tentatives bornées, seulement sur des erreurs transitoires et des opérations idempotentes
  (`REL-IDEMP-001`). Avec `@Retryable` de Spring Framework 7, la valeur par défaut retente sur toute exception
  (3 nouvelles tentatives, 1 seconde d'intervalle) : restreindre avec `includes` et fixer délais, facteur et gigue.

## Exécution asynchrone et threads
- Exécuteurs `@Async` et planificateurs bornés (`SPRING-OPS-001`). Déclarer un bean `Executor` remplace l'exécuteur
  configuré automatiquement ; Spring MVC, WebFlux et GraphQL attendent toujours un bean nommé
  `applicationTaskExecutor`.
- Threads virtuels (Java 21 ou plus) : `spring.threads.virtual.enabled=true`. L'exécuteur configuré automatiquement
  devient alors un `SimpleAsyncTaskExecutor` à threads virtuels, et les propriétés de pool ne s'appliquent plus :
  la concurrence reste bornée par le pool de connexions et les limites explicites (`PERF-RES-001`). C'est une
  décision d'exploitation, mesurée (`PERF-MEASURE-001`), pas une optimisation par défaut.

## Exploitation
- Journaux structurés si le projet les utilise (`logging.structured.format.console`, formats `ecs`, `gelf`,
  `logstash`) ; identifiant de corrélation ; aucune donnée sensible (`OBS-LOG-001`, `SEC-LOG-001`).
- Actuator : par défaut, seul `health` est exposé en HTTP et le détail de santé n'est pas montré (`never`). Lister
  explicitement les endpoints exposés (`management.endpoints.web.exposure.include`), protéger les endpoints de
  gestion par une chaîne de sécurité dédiée, jamais `*` en production (`SPRING-SEC-003`, `REL-HEALTH-001`).
- Arrêt gracieux : activé par défaut avec Tomcat, Jetty et Reactor Netty dans la documentation actuelle ; délai par
  `spring.lifecycle.timeout-per-shutdown-phase`. Sur une version plus ancienne, vérifier la page « Graceful Shutdown »
  de cette version (`REL-SHUTDOWN-001`).
- Métriques et traces sans étiquette sensible ni à cardinalité non bornée (`OBS-METRIC-001`).

## Vérifier
Build complet du projet (`./mvnw verify` ou `./gradlew build`), puis
`python3 engineering-framework/tools/engstd.py gate --only 'java.*'`. Rapporter les commandes et leurs résultats ;
ce qui n'est pas exécuté est `NOT_RUN`.

## Sources
Consultées le 2026-12-06.
- Spring Boot, page du projet et politique de support : https://spring.io/projects/spring-boot,
  https://github.com/spring-projects/spring-boot/wiki/Supported-Versions
- *System Requirements* (4.2 et 3.5) : https://docs.spring.io/spring-boot/system-requirements.html,
  https://docs.spring.io/spring-boot/3.5/system-requirements.html
- *Spring Boot 4.0 Migration Guide* et *Release Notes* :
  https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide,
  https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes
- Référence Spring Boot : `features/external-config`, `web/servlet`, `web/graceful-shutdown`,
  `features/task-execution-and-scheduling`, `io/rest-client`, `features/logging`, `actuator/endpoints`
  (https://docs.spring.io/spring-boot/reference/).
- Spring Framework, *Resilience Features* : https://docs.spring.io/spring-framework/reference/core/resilience.html
