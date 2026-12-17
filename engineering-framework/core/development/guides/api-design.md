# Guide — Conception d'API

Méthode de la skill `api-designer`. Objectif : un contrat clair, sûr et compatible, conçu avant l'implémentation et
cohérent avec les conventions existantes du projet. Les conventions du projet (style d'URL, format d'erreur,
pagination, versionnement) priment sur ce guide.

## Démarche
1. **Relever les conventions existantes** — endpoints voisins, spécification OpenAPI ou annotations, format d'erreur
   (RFC 9457 s'il est déjà utilisé), pagination, nommage des champs, dates et montants.
2. **Modéliser les ressources et opérations** — noms de ressources, méthodes HTTP selon leur sémantique (RFC 9110 :
   méthodes sûres et idempotentes), codes de statut précis (`201` avec emplacement à la création, `204`, `400`
   validation, `401` non authentifié, `403` refusé, `404` absent ou non visible, `409` conflit, `422` si le projet
   l'utilise).
3. **Définir les DTO** — séparés des entités de persistance ; seulement les champs nécessaires ; champs modifiables
   listés explicitement (pas d'affectation de masse) (`ARC-CONTRACT-001`, `SEC-AUTHZ-004`).
4. **Valider les entrées** — types, formats, bornes, tailles, listes autorisées, côté serveur (`SEC-INPUT-001`).
5. **Autoriser chaque opération** — rôle ou permission (niveau fonction), propriété et tenant de la ressource
   (niveau objet), champs visibles et modifiables (niveau propriété) ; refus par défaut (`SEC-AUTHZ-001`,
   `SEC-AUTHZ-002`, `SEC-AUTHZ-003`, `SEC-AUTHZ-004`). Ne pas révéler l'existence d'une ressource non visible si le
   projet répond `404` dans ce cas.
6. **Erreurs** — format unique, message utile, aucun détail interne (trace, SQL, classe) (`SEC-ERR-001`).
7. **Collections** — pagination obligatoire et taille maximale, tri et filtres sur des champs autorisés
   (`PERF-RES-001`, `PERF-DB-001`).
8. **Effets de bord** — opérations non idempotentes rejouables (clé d'idempotence, contrainte d'unicité), concurrence
   (version, `409`) (`REL-IDEMP-001`).
9. **Données sensibles** — jamais dans l'URL ni la chaîne de requête ; réponses minimales (`SEC-DATA-001`).
10. **Abus** — limitation de débit sur les opérations coûteuses ou sensibles (`SEC-RATE-001`) ; CORS restrictif si
    l'API est appelée depuis un navigateur (`SEC-CORS-001`).
11. **Compatibilité** — ajout de champ optionnel ou d'opération : compatible ; retrait, renommage, changement de type
    ou de sémantique, nouveau champ obligatoire : incompatible, à décider et versionner (`MSVC-CONTRACT-001` en
    microservices).
12. **Documenter** — contrat à jour, exemples, erreurs, règles d'accès (`DOC-API-001`).

## Sortie
```text
Opération : <MÉTHODE> <chemin> — <but>
Accès : <rôle/permission> ; propriété : <règle> ; tenant : <règle>
Entrée : <DTO, champs, validations> — Sortie : <DTO, codes de statut>
Erreurs : <code — cas>
Pagination / idempotence / limitation : …
Compatibilité : compatible | incompatible (décision : …)
```

## Contrôles liés
`ARC-CONTRACT-001`, `SEC-INPUT-001`, `SEC-AUTHZ-001`, `SEC-AUTHZ-002`, `SEC-AUTHZ-003`, `SEC-AUTHZ-004`,
`SEC-ERR-001`, `SEC-DATA-001`, `SEC-RATE-001`, `SEC-CORS-001`, `REL-IDEMP-001`, `PERF-RES-001`, `DOC-API-001`,
`TST-AUTHZ-001`, `MSVC-CONTRACT-001` (profil microservices).
