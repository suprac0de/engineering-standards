# Guide de persistance (JPA, Hibernate, Spring Data, Flyway, Liquibase)

Entités, requêtes, transactions et migrations dans un backend Spring Boot. Méthode générale (modèle, contraintes,
migrations compatibles, données sensibles) : `core/development/guides/database.md`.

## Versions
- **Correspondance** : Spring Boot 4.0 embarque Hibernate 7 et Jakarta Persistence 3.2 (notes de version) ; Spring
  Boot 3.x embarque Hibernate 6. La version de Spring Data JPA suit celle de Spring Boot.
- **Changements de 4.x à connaître** : Flyway et Liquibase exigent leur starter (`spring-boot-starter-flyway`,
  `spring-boot-starter-liquibase`) ; `hibernate-jpamodelgen` devient `hibernate-processor` ; `@EntityScan` change de
  package (`org.springframework.boot.persistence.autoconfigure`).
- **Spring Data JPA 4** : `@Param` devient facultatif si le code est compilé avec `-parameters`.
- **Version inconnue** : suivre les requêtes et les migrations existantes du module ; ne changer ni d'outil de
  migration ni de version d'Hibernate dans une tâche fonctionnelle (`MNT-DEPS-001`).

## Entités et contrats
- Une entité n'est jamais exposée par l'API ni liée directement à une requête : DTO ou projection en sortie, commande
  validée en entrée (`ARC-CONTRACT-001`, `SEC-AUTHZ-004`).
- Une entité JPA n'est pas un `record` (classe non finale, constructeur sans argument exigés). Pas d'`equals`,
  `hashCode` ni `toString` générés sur toutes les associations : chargements paresseux déclenchés et récursion.
- Montants en `BigDecimal` sur une colonne décimale de précision et d'échelle adaptées (`SPRING-MONEY-001`).
- Invariants critiques garantis aussi par la base : contraintes `NOT NULL`, `UNIQUE`, clés étrangères, `CHECK`.

## Requêtes
- Requêtes dérivées, `@Query` avec paramètres nommés (`:nom`), Criteria API ou `JdbcTemplate` avec paramètres ;
  jamais de concaténation d'une entrée dans du JPQL ou du SQL natif (`SPRING-SEC-008`, `SEC-INJ-001`).
- Tri dynamique : Spring Data refuse par défaut un `Order` contenant un appel de fonction ; `JpaSort.unsafe` contourne
  cette protection et n'est acceptable qu'avec une liste blanche de champs. Un champ de tri reçu du client est toujours
  confronté à une liste blanche.
- `@Modifying` : le contexte de persistance n'est pas vidé par défaut (`clearAutomatically = false`) ; les entités
  déjà chargées peuvent être périmées après une mise à jour en masse.

## Chargement et performance
- Lectures : projections (interfaces ou `record`) quand l'écran ou l'API n'a pas besoin de l'entité entière.
- N+1 : `JOIN FETCH` ou `@EntityGraph` pour les associations réellement utilisées ; vérifier le nombre de requêtes
  émises dans un test ou dans les journaux de développement (`PERF-DB-001`).
- Pagination bornée ; attention au coût de la requête de comptage sur les grandes tables.
- Index déduits des requêtes réelles et vérifiés par le plan d'exécution (`PERF-MEASURE-001`).
- `spring.jpa.open-in-view` est activé par défaut : la session reste ouverte jusqu'au rendu de la réponse et des
  chargements paresseux peuvent s'exécuter hors de toute transaction applicative. Pour un nouveau projet, le
  désactiver explicitement ; dans un projet existant, c'est un changement de comportement à tester, pas un détail.

## Transactions
- `@Transactional` sur les services applicatifs, pas sur les contrôleurs ; aucun appel réseau long dans une
  transaction (`SPRING-TX-001`).
- Les transactions passent par un proxy : un appel interne (`this.methode()`) n'ouvre pas de transaction.
- Par défaut, seules une `RuntimeException` ou une `Error` provoquent l'annulation ; une exception vérifiée valide la
  transaction. Utiliser `rollbackFor` ou la convention du projet (Spring Framework 6.2 propose
  `@EnableTransactionManagement(rollbackOn = ALL_EXCEPTIONS)`).
- `readOnly = true` pour les lectures : c'est une indication transmise au pilote et à Hibernate, pas une protection.
  Les méthodes de lecture des dépôts Spring Data sont déjà en lecture seule ; une méthode de requête déclarée dans un
  dépôt n'a aucune configuration transactionnelle par défaut.

## Concurrence
- Invariant concurrent (« un seul X en cours ») : contrainte unique ou verrou en base, conflit traduit en réponse
  claire (409) ; une vérification applicative seule ne suffit pas (`REL-IDEMP-001`).
- Verrouillage optimiste avec un champ `@Version` pour les mises à jour concurrentes d'une même entité ; traiter
  l'échec (`OptimisticLockingFailureException`) explicitement. Verrou pessimiste (`@Lock`) seulement si la mesure le
  justifie.

## Migrations
- Un seul mécanisme de création du schéma : Flyway ou Liquibase seul, sans `schema.sql` ni `data.sql` à côté. Flyway :
  `classpath:db/migration`, fichiers `V<VERSION>__<NOM>.sql` ; Liquibase : `db/changelog/db.changelog-master.yaml`.
- `spring.jpa.hibernate.ddl-auto` vaut `create-drop` pour une base embarquée sans outil de migration, `none` sinon ;
  ne jamais laisser Hibernate modifier le schéma d'un environnement partagé. `validate` détecte un écart entre
  entités et schéma.
- Une migration appliquée n'est jamais modifiée : en ajouter une nouvelle. Évolutions compatibles en plusieurs étapes
  (ajouter, migrer, retirer) quand l'ancienne et la nouvelle version de l'application coexistent.
- Toute migration destructive (suppression de colonne ou de table, réécriture de données) exige un accord explicite et
  une stratégie de retour arrière (`REL-ROLLBACK-001`, `REL-BACKUP-001`). Tests : `TST-MIG-001` (voir
  [`spring-testing.md`](spring-testing.md)).

## Données sensibles
- Classification des colonnes sensibles (`SEC-DATA-002`) ; aucune valeur sensible dans les journaux : la
  journalisation SQL avec valeurs des paramètres reste un réglage de poste de développement (`SEC-LOG-001`).

## Sources
Consultées le 2026-12-06.
- Spring Boot, *Data Initialization* et *SQL Databases* : https://docs.spring.io/spring-boot/how-to/data-initialization.html,
  https://docs.spring.io/spring-boot/reference/data/sql.html
- Spring Boot 4.0, notes de version et guide de migration :
  https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes,
  https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide
- Spring Data JPA : *Transactionality*, *JPA Query Methods*, *Projections*, *Locking*
  (https://docs.spring.io/spring-data/jpa/reference/).
- Spring Framework, *Using @Transactional* :
  https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html
- OWASP Cheat Sheet Series : `SQL_Injection_Prevention_Cheat_Sheet`, `Query_Parameterization_Cheat_Sheet`.
