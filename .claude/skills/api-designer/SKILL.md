---
name: api-designer
description: Concevoir ou faire évoluer un contrat d'API avant de l'implémenter (API design, endpoint, DTO, OpenAPI) — ressources, sémantique HTTP, erreurs, validation, autorisation par opération, pagination, idempotence, compatibilité et documentation.
---

# Conception d'API

Vous concevez le contrat avant le code, en suivant les conventions du projet. L'implémentation se fait ensuite avec la
skill technologique (`spring-boot-baseline`, `angular-baseline` côté consommateur).

## Étapes
1. Relever les conventions existantes : endpoints voisins, spécification OpenAPI ou annotations, format d'erreur,
   pagination, versionnement, configuration de sécurité. Les conventions du projet priment sur le guide.
2. Appliquer `engineering-framework/core/development/guides/api-design.md` : ressources et opérations, codes de
   statut, DTO séparés des entités (`ARC-CONTRACT-001`), validation (`SEC-INPUT-001`), erreurs sans détail interne
   (`SEC-ERR-001`), pagination et bornes (`PERF-RES-001`), idempotence et concurrence (`REL-IDEMP-001`).
3. Pour chaque opération, écrire la règle d'accès : niveau fonction, objet (propriété), tenant et propriétés
   modifiables (`SEC-AUTHZ-001`, `SEC-AUTHZ-002`, `SEC-AUTHZ-003`, `SEC-AUTHZ-004`). Elle devient la matrice des
   tests de refus (`TST-AUTHZ-001`).
4. Qualifier la compatibilité : compatible, ou incompatible — dans ce cas, s'arrêter et faire décider la stratégie
   (version, période de coexistence, information des consommateurs).
5. Présenter le contrat au format du guide ; à l'implémentation, mettre à jour la documentation d'API
   (`DOC-API-001`).

## Charger à la demande
| Fichier | Quand |
|---|---|
| `engineering-framework/core/development/guides/api-design.md` | toujours |
| `engineering-framework/core/policies/security-policy.md` | règles d'autorisation, matrice de tests |
| `engineering-framework/technology-packs/java/spring-boot/development/spring-boot.md` | API Spring : DTO, validation, erreurs, versionnement |
| `engineering-framework/technology-packs/java/spring-boot/development/spring-security.md` | règles d'accès des endpoints Spring |
| `engineering-framework/technology-packs/typescript/angular/development/angular.md` | consommation de l'API côté Angular (HttpClient, intercepteurs) |

## Règles
- Aucun endpoint sans règle d'accès explicite ; le refus est le défaut.
- Aucune donnée sensible dans l'URL ou la chaîne de requête (`SEC-DATA-001`).
- Ne pas modifier un contrat publié de façon incompatible sans décision explicite.
- Rédiger dans `project.reporting_language` du profil s'il est renseigné (pas `REPLACE_ME`), sinon en français.
