# Guide Java

Pratiques du langage pour le code backend du pack `java/spring-boot`. Complète `core/development/principles/design.md`
et `core/development/guides/secure-coding.md`.

## Versions
- **Plage du pack** : Java 17 ou plus récent (`pack.yml`). Spring Boot 3.5 est compatible jusqu'à Java 25 ;
  Spring Boot 4.2 jusqu'à Java 27 (pages « System Requirements »).
- **Lire la version** : `<java.version>` ou `<maven.compiler.release>` (Maven), `JavaLanguageVersion.of(n)` (toolchain
  Gradle), `stack.backend.java_version` du profil. Le niveau de langage compilé compte, pas le JDK installé sur le
  poste.
- **Version inconnue** : écrire du Java 17 et le signaler dans le compte rendu.
- **Fonctionnalités par version** (devenues définitives, d'après « Java Language Updates » et les guides Oracle) :

| Fonctionnalité | Définitive en | Usage |
|---|---|---|
| expressions `switch`, blocs de texte | 14, 15 | toujours disponibles dans la plage du pack |
| `record`, filtrage par motif avec `instanceof` | 16 | toujours disponibles |
| classes et interfaces `sealed` | 17 | toujours disponibles |
| filtrage par motif dans `switch`, motifs de record | 21 | Java 21 ou plus |
| collections séquencées (`SequencedCollection` : `getFirst()`, `getLast()`, `reversed()`) | 21 | Java 21 ou plus |
| threads virtuels | 21 | Java 21 ou plus, voir « Concurrence » |
| variables et motifs anonymes (`_`) | 22 | Java 22 ou plus |
| corps de constructeur flexibles, déclarations `import module` | 25 | Java 25 ou plus |
| `ScopedValue` | 25 | Java 25 ou plus |

- **Fonctionnalités en préversion** (par exemple la concurrence structurée ou les types primitifs dans les motifs en
  Java 25) : jamais dans le code de production, sauf si le projet compile déjà avec `--enable-preview` par décision
  explicite.

## Modéliser
- **Porteurs de données immuables** (DTO, commandes, événements, objets valeur) : `record`. Valider les invariants
  dans le constructeur compact et rejeter tôt une valeur invalide (`CQ-TYPE-001`, `SEC-INPUT-001`). Un `record` est
  `final` : il ne convient pas comme entité JPA (voir [`persistence.md`](persistence.md)).
- **Ensembles fermés** : `enum` pour des constantes ; interface `sealed` dont les implémentations sont des `record`
  pour des états ou des résultats portant des données. Depuis Java 21, un `switch` sur un type `sealed` sans branche
  `default` est vérifié exhaustif par le compilateur : un nouveau cas ajouté plus tard provoque une erreur de
  compilation au lieu d'un oubli silencieux. En Java 17, utiliser `instanceof` avec motif ou des méthodes
  polymorphes.
- **Objets du domaine** : comportement et données ensemble ; pas d'accesseurs en écriture sur un état qui a des
  invariants (`ARC-DESIGN-001`). Préférer la composition à l'héritage ; ne créer d'interface que pour une frontière
  réelle ou plusieurs implémentations.

## Absence de valeur
- `Optional` comme type de retour quand l'absence est un résultat normal ; jamais comme champ, paramètre ni élément de
  collection. Une collection vide plutôt que `null`.
- Avec Spring Framework 7 (Spring Boot 4), les annotations JSpecify (`@NullMarked` au niveau du package,
  `@Nullable` sur le type) remplacent celles de `org.springframework.lang`, dépréciées. Suivre la convention déjà
  en place dans le projet ; ne pas en mélanger deux.

## Collections et immuabilité
- `List.of`, `Set.of`, `Map.of` et `List.copyOf` produisent des collections non modifiables qui refusent `null` ;
  `Stream.toList()` renvoie une liste non modifiable.
- Copier défensivement une collection mutable reçue ou exposée par un objet qui a des invariants.
- Aucun état statique mutable partagé.

## Exceptions
- Suivre la hiérarchie d'exceptions du projet ; une exception métier porte un message utile et, si elle est
  enveloppée, sa cause.
- Jamais de `catch` vide ni d'exception avalée ; ne pas journaliser puis relancer la même exception à chaque couche
  (`CQ-ERR-001`). La traduction en réponse HTTP se fait à un seul endroit (voir [`spring-boot.md`](spring-boot.md)).
- `try`-with-resources pour toute ressource `AutoCloseable`.
- Avec `@Transactional`, une exception vérifiée ne provoque pas de retour arrière par défaut (voir
  [`persistence.md`](persistence.md)).

## Montants, nombres et dates
- Montants : `BigDecimal` (ou entier en unité minimale si c'est la convention du projet), jamais `double` ni
  `float` (`SPRING-MONEY-001`, `CQ-MONEY-001`). Construire depuis une chaîne ou `BigDecimal.valueOf`, jamais avec
  `new BigDecimal(double)` ; `RoundingMode` explicite ; comparer avec `compareTo`, car `equals` tient compte de
  l'échelle (`2.0` et `2.00` sont différents pour `equals`).
- Dates : `java.time` ; `Instant` pour un horodatage, zone (`ZoneId`) explicite pour une date civile. Injecter un
  `Clock` pour rendre le temps testable (`TST-QUAL-001`).

## Concurrence
- Préférer l'immuabilité et les outils de `java.util.concurrent` aux verrous écrits à la main.
- **Threads virtuels** (Java 21 ou plus), d'après le guide Oracle :
  - adaptés aux tâches qui passent l'essentiel de leur temps bloquées en entrée-sortie, pas aux calculs longs ; ils
    apportent du débit, pas une latence plus faible ;
  - ne jamais les mettre en pool : un thread virtuel par tâche ; limiter la concurrence avec un `Semaphore` ;
  - ne pas mettre en cache d'objets coûteux dans un `ThreadLocal` ; pour transmettre un contexte en Java 25, envisager
    `ScopedValue` ;
  - un thread virtuel est épinglé à son thread porteur pendant un appel natif ou une fonction étrangère : surveiller
    l'événement JFR `jdk.VirtualThreadPinned`.
  - les ressources partagées restent bornées : le pool de connexions à la base limite toujours la concurrence utile
    (`PERF-RES-001`). Leur activation dans Spring Boot est décrite dans [`spring-boot.md`](spring-boot.md).

## API Java sensibles
| API | Pratique | Contrôles |
|---|---|---|
| `ObjectInputStream` | jamais sur des données non fiables ; formats de données (JSON) avec types attendus | `SEC-DESER-001` |
| analyseurs XML | DTD et entités externes désactivées | `SEC-DESER-001` |
| `ProcessBuilder`, `Runtime.exec` | liste d'arguments fixe, jamais de chaîne de commande construite à partir d'une entrée | `SEC-INJ-002` |
| chemins de fichiers | nom généré ; `Path.normalize()` puis vérification que le chemin reste sous la racine autorisée | `SEC-FILE-001` |
| aléa | `SecureRandom` pour un jeton, un identifiant non devinable ou un sel | `SEC-CRYPTO-001` |
| journaux | aucun secret, jeton ni donnée personnelle complète ; valeurs non fiables neutralisées (retours à la ligne) ou journaux structurés | `SEC-LOG-001` |

## Lisibilité
- Méthodes et classes courtes et cohésives (`CQ-SIZE-001`) ; `var` seulement quand le type est évident à droite de
  l'affectation.
- Blocs de texte pour le SQL, le JSON ou le HTML des tests plutôt que des concaténations.

## Sources
Consultées le 2026-12-06.
- Oracle, *Java Language Updates* (release 25), tableau des fonctionnalités par version :
  https://docs.oracle.com/en/java/javase/25/language/java-language-changes-release.html
- Oracle, *Virtual Threads* (Java 25) : https://docs.oracle.com/en/java/javase/25/core/virtual-threads.html
- Oracle, *Scoped Values* et *Structured Concurrency* (Java 25) :
  https://docs.oracle.com/en/java/javase/25/core/scoped-values.html,
  https://docs.oracle.com/en/java/javase/25/core/structured-concurrency.html
- Oracle, *Creating Sequenced Collections, Sets, and Maps* (Java 21) :
  https://docs.oracle.com/en/java/javase/21/core/creating-sequenced-collections-sets-and-maps.html
- Spring Boot, *System Requirements* (4.2 et 3.5) : https://docs.spring.io/spring-boot/system-requirements.html,
  https://docs.spring.io/spring-boot/3.5/system-requirements.html
- Spring Framework, *Null-safety* : https://docs.spring.io/spring-framework/reference/core/null-safety.html
- OWASP Cheat Sheet Series : `Java_Security_Cheat_Sheet`, `Deserialization_Cheat_Sheet`.
