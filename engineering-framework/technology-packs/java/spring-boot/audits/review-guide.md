# Guide de revue Spring Boot

Complète les procédures du Core ([`core/audits/`](../../../../core/audits/)) avec les points où les défauts Spring se cachent le plus souvent. Chaque constat doit citer un fichier et une ligne, et être rattaché à un contrôle.

| Où regarder | Quoi chercher | Contrôle |
|---|---|---|
| Beans `SecurityFilterChain` | Règle finale absente, `permitAll()` large, matchers mal ordonnés, plusieurs chaînes sans `securityMatcher` | `SPRING-SEC-001` |
| Services applicatifs | Méthodes sensibles sans `@PreAuthorize` ni contrôle explicite ; propriété non vérifiée | `SPRING-SEC-002`, `SEC-AUTHZ-002` |
| `application*.yml` / `.properties` par profil | `management.endpoints.web.exposure.include=*`, `server.error.include-stacktrace`, secrets en clair | `SPRING-SEC-003`, `SPRING-ERR-001`, `SEC-SECRET-001` |
| Configuration CSRF/CORS | `csrf.disable()` non justifié, `allowedOrigins("*")` avec credentials | `SPRING-SEC-004`, `SPRING-SEC-005` |
| Configuration resource server | Pas de validateur d'audience, algorithmes non restreints | `SPRING-SEC-006` |
| Dépôts, `@Query`, `JdbcTemplate`, `EntityManager` | Concaténation, `ORDER BY` dynamique sans liste blanche | `SPRING-SEC-008` |
| Contrôleurs | Entités JPA exposées ou liées directement, logique métier | `SEC-AUTHZ-004`, `ARC-LAYER-001` |
| `@Transactional` | Sur contrôleurs, appels réseau dans une transaction | `SPRING-TX-001` |
| Jackson | Typage polymorphe par défaut activé | `SEC-DESER-001` |
| Tests | Absence de tests de refus (`@WithMockUser` avec mauvais rôle, mauvais propriétaire) | `SPRING-TEST-001` |

## Commandes de vérification utiles (lecture seule)
- `python3 engineering-framework/tools/engstd.py controls --domain security` : contrôles applicables et justification.
- `python3 engineering-framework/tools/engstd.py gate --only java.maven.verify` : build et tests seuls.
- Recherches ciblées, par exemple `grep -rn "permitAll\|csrf\|allowedOrigins" src/main/java`.
