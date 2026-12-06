---
name: spring-boot-baseline
description: Implémenter du code backend Java/Spring Boot/Spring Security selon le socle d'architecture, de sécurité et de tests du framework (implement backend, Spring Boot code). À utiliser pour écrire ou modifier du code backend, pas pour le relire après coup (utiliser code-review ou security-audit).
---

# Socle d'implémentation Spring Boot

Vous implémentez, vous n'auditez pas. Utilisez `code-review` ou `security-audit` pour challenger le résultat : ce skill
ne remplace pas une revue indépendante (`DSO-REVIEW-001`).

1. Avant d'écrire du code, lire `engineering-framework/project/project-profile.yml`,
   `engineering-framework/technology-packs/java/spring-boot/README.md`,
   `engineering-framework/core/policies/quality-policy.md` et `engineering-framework/core/policies/security-policy.md`,
   puis les guides du pack utiles à la tâche (table ci-dessous), en commençant par leur section « Versions ».
   Respecter la version réelle de Java et de Spring Boot et le style d'architecture du projet
   (`engineering-framework/architecture-profiles/README.md`) ; ne pas supposer de valeurs par défaut. `REPLACE_ME`
   signifie « non défini » : une version inconnue est signalée comme hypothèse, et seules les API communes à la plage
   du pack sont utilisées. `python3 engineering-framework/tools/engstd.py controls --explain` liste les contrôles
   applicables au projet. Pour une tâche non triviale, `development-workflow` classe la tâche et choisit le workflow.
2. Placer le changement dans la bonne couche : API/web (mapping HTTP, validation, mapping de réponse uniquement) →
   application (cas d'usage, frontières transactionnelles, orchestration) → domaine (règles métier, indépendantes du
   framework quand c'est raisonnable) → infrastructure (JPA, dépôts, messagerie, API externes). Pas de logique métier
   dans les contrôleurs ni dans les entités JPA (`ARC-LAYER-001`).
3. Appliquer SOLID à bon escient, pas par rituel (`ARC-DESIGN-001`) : une seule raison de changer par classe (séparer
   orchestration, règles métier et entrées-sorties) ; dépendre d'une abstraction (interface, port) à une frontière de
   couche et laisser Spring injecter l'implémentation, plutôt qu'instancier l'infrastructure depuis le domaine ou
   l'application ; préférer la composition à l'héritage, réservé à une vraie relation « est un » dont les sous-types
   respectent le contrat (Liskov) ; garder des interfaces étroites. Ne pas créer d'abstraction dont une seule
   implémentation n'a pas besoin.
4. L'autorisation n'est jamais facultative : contrôle au niveau méthode pour chaque cas d'usage sensible, pas seulement
   des règles d'URL (`SPRING-SEC-002`) ; vérification de la propriété de l'objet et du tenant dans le service ou le cas
   d'usage — le bon rôle ne suffit pas, la ressource doit appartenir à l'appelant (`SEC-AUTHZ-002`, `SEC-AUTHZ-003`).
5. Persistance : paramètres liés uniquement, jamais de SQL/JPQL concaténé (`SEC-INJ-001`, `SPRING-SEC-008`).
   Frontières transactionnelles explicites dans la couche application (`SPRING-TX-001`). Pour les invariants concurrents
   (« un seul X en cours »), préférer une contrainte en base (index unique, verrou consultatif) à une vérification
   applicative seule, et renvoyer un conflit clair (409) au perdant (`REL-IDEMP-001`).
6. Les DTO ne sont pas des entités : garder les contrats d'API séparés des modèles de persistance quand le projet le
   fait déjà (`ARC-CONTRACT-001`) ; pas de raccourci qui les fusionne sous la pression du délai.
7. Erreurs : jamais de trace de pile, de SQL, de nom de classe interne ni de chemin de fichier côté client. Passer par
   le modèle d'erreur existant (par exemple RFC 9457 s'il est déjà utilisé) ; ne pas inventer un second format
   (`SPRING-ERR-001`, `SEC-ERR-001`).
8. Journaux : structurés, avec identifiants de corrélation si le projet en a ; jamais de secret, de jeton ni
   d'enregistrement personnel ou financier complet (`SEC-LOG-001`, `OBS-LOG-001`).
9. Montants : utiliser le type déjà employé par le code (en général `BigDecimal`, jamais `double`/`float`) ; ne jamais
   changer de représentation pour un seul nouveau chemin de code (`SPRING-MONEY-001`).
10. Tests : tests unitaires de la règle métier, tests d'intégration de la persistance, de la sécurité et de la
    configuration, et tests de refus explicites (mauvais rôle, mauvais propriétaire, mauvais tenant, anonyme) pour
    chaque nouvel endpoint protégé — pas seulement le cas nominal (`TST-AUTHZ-001`, `SPRING-TEST-001`, `TST-NEG-001`).
11. Exécuter les vraies commandes de vérification du projet avant de déclarer le travail terminé, d'abord les plus
    ciblées, puis plus larges : formateur et lint s'ils sont configurés, build complet (`./mvnw verify` ou équivalent
    Gradle), puis `python3 engineering-framework/tools/engstd.py gate --only 'java.*'` si Python est disponible.
    Rapporter les commandes exactes et leurs résultats ; ce qui n'a pas été exécuté est `NOT_RUN`. Ne jamais
    supprimer, désactiver ni affaiblir un test pour obtenir un build vert.
12. Si un changement affaiblit un contrôle de sécurité existant (désactiver CSRF, élargir CORS, relâcher une
    autorisation), s'arrêter et demander une approbation explicite — ne pas la déduire de la description du ticket.

## Charger à la demande
| Guide (`engineering-framework/technology-packs/java/spring-boot/development/`) | Quand |
|---|---|
| `README.md` | toujours : carte des guides et règles communes |
| `java.md` | modèle, types, exceptions, concurrence, montants, dates, API Java sensibles |
| `spring-boot.md` | configuration, couche web, clients HTTP, exécution asynchrone, Actuator, arrêt |
| `spring-security.md` | règle d'accès, authentification, jetons, CSRF, CORS, sessions |
| `spring-testing.md` | écrire ou modifier des tests |
| `persistence.md` | entités, requêtes, transactions, verrous, migrations |

## Compte rendu
Modèle complet : `engineering-framework/core/templates/delivery-report.md`.
Ce qui a changé, les couches touchées, pourquoi le contrôle d'autorisation et de propriété est correct dans ce cas, les
commandes de vérification exécutées avec leurs résultats, les vérifications `NOT_RUN` et les limites. Rédiger dans
`project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
