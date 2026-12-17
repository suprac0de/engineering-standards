# Technology Pack `java/spring-boot`

**Statut : implémenté** — version du pack 2.1.0. Java ≥ 17, Spring Boot ≥ 3.0 et < 5.0 (voir `pack.yml`).

Ce pack raffine les contrôles universels du Core pour Spring Boot et Spring Security, et fournit les vérifications Maven et Gradle exécutées par `engstd gate`. Il ne redéfinit aucune exigence du Core : chaque contrôle `SPRING-*` déclare le contrôle du Core qu'il raffine (`refines`).

| Élément | Fichier |
|---|---|
| Manifeste (versions, détection, outils, limites) | [`pack.yml`](pack.yml) |
| Contrôles `SPRING-*` | [`controls/controls.yml`](controls/controls.yml) |
| Vérifications automatisées | [`quality-gates/checks.yml`](quality-gates/checks.yml) |
| Checklist de sortie | [`checklists/backend.md`](checklists/backend.md) |
| Guide de revue | [`audits/review-guide.md`](audits/review-guide.md) |
| Guides de développement (Java, Spring Boot, Spring Security, tests, persistance) | [`development/`](development/README.md) |

## Détection
Un composant est détecté dans tout dossier (profondeur ≤ 3, hors `target/`, `build/`, `node_modules/`…) contenant un `pom.xml` qui mentionne `spring-boot`, ou un `build.gradle(.kts)` qui mentionne `org.springframework.boot`. Les versions Java et Spring Boot sont lues par expressions régulières (limite : les versions héritées d'un BOM ou d'un catalogue Gradle ne sont pas résolues).

## Vérifications

| Check | Exécuté si | Sinon |
|---|---|---|
| `java.maven.verify` / `java.gradle.build` | `pom.xml` / `build.gradle(.kts)` présent | NOT_APPLICABLE |
| `java.maven.checkstyle` / `java.gradle.checkstyle` | plugin configuré | NOT_RUN (plugin absent) |
| `java.maven.spotbugs` / `java.gradle.spotbugs` | plugin configuré | NOT_RUN |
| `java.maven.spotless` / `java.gradle.spotless` | plugin configuré | NOT_RUN |
| `java.maven.dependency-check` | `failBuildOnCVSS` configuré | NOT_RUN |

Le wrapper (`./mvnw`, `./gradlew`) est préféré à l'outil global. Les commandes sont personnalisables dans `engineering-framework/project/quality-gates.yml` (`overrides`).

## Guide d'implémentation (repris de la baseline 1.x)

Résumé par thème ; le détail, avec les différences entre versions et les sources, est dans les
[guides de développement](development/README.md).

### Structure applicative — `ARC-LAYER-001`, `SPRING-TX-001`
Adapter à l'architecture retenue ; ne pas imposer des patterns de microservices à un monolithe.
- **API/web** : mapping HTTP, validation des requêtes, mapping des réponses ; aucune orchestration métier.
- **Application** : cas d'usage, frontières transactionnelles, orchestration.
- **Domaine** : règles et invariants métier ; indépendant du framework lorsque c'est praticable.
- **Infrastructure** : JPA/dépôts, messagerie, API externes, système de fichiers, cloud.
- **Sécurité** : politique d'authentification et d'autorisation explicite ; éviter les contrôles ad hoc dispersés.

### Sécurité
- `SecurityFilterChain` : ordre des matchers compris, refus par défaut — `SPRING-SEC-001`.
- Autorisation au niveau méthode pour les cas d'usage sensibles, pas seulement par URL — `SPRING-SEC-002`.
- Propriété de l'objet vérifiée dans la couche service/cas d'usage — `SEC-AUTHZ-002`.
- JWT : signature, émetteur, audience, expiration, not-before, algorithmes admis, rotation des clés — `SPRING-SEC-006`.
- CSRF décidé selon le transport des credentials ; ne pas le désactiver par réflexe — `SPRING-SEC-004`.
- CORS limité aux origines, méthodes et en-têtes connus ; jamais d'origine générique avec credentials — `SPRING-SEC-005`.
- Actuator : exposer le strict nécessaire et protéger les endpoints de gestion sensibles — `SPRING-SEC-003`.
- Désérialisation, upload, redirections, SSRF, traversée de chemin, affectation de masse — `SEC-DESER-001`, `SEC-FILE-001`, `SEC-SSRF-001`, `SEC-AUTHZ-004`.
- Signatures et anti-rejeu des webhooks — `SEC-WEBHOOK-001`.
- Erreurs sûres et journaux structurés avec identifiants de corrélation — `SPRING-ERR-001`, `OBS-LOG-001`.

### Persistance
- Paramètres liés uniquement ; jamais de concaténation d'entrées dans le SQL — `SPRING-SEC-008`.
- Transactions au niveau application/cas d'usage — `SPRING-TX-001`.
- Isolation, verrous, nouvelles tentatives et idempotence des flux concurrents — `REL-IDEMP-001`.
- Index issus des requêtes réelles, plans d'exécution, pas de N+1, pagination bornée — `PERF-DB-001`.
- Migrations traitées comme du code de production, testées en avant, avec stratégie de restauration — `TST-MIG-001`.

### Fiabilité et exploitation
- Configuration externalisée et validée au démarrage — `REL-CONF-001`.
- Sondes de santé fidèles sans fuite d'informations internes — `REL-HEALTH-001`.
- Délais, tentatives bornées avec backoff et gigue, coupe-circuits si justifié — `REL-TIMEOUT-001`.
- Pools de connexions et d'exécution bornés, arrêt gracieux — `SPRING-OPS-001`.
- Métriques, traces et journaux sans étiquettes sensibles — `OBS-METRIC-001`.
- Restauration des sauvegardes testée, pas seulement leur création — `REL-BACKUP-001`.

## Limites
Voir la section `limitations` de [`pack.yml`](pack.yml). Le pack n'inclut pas de règles Semgrep ou SpotBugs propres : il exécute celles que le projet configure.
