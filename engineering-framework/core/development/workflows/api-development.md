# Workflow — Développement ou évolution d'API

Type `api` de la table de routage (taille minimale `small`). Tailles, notation des étapes et règles communes :
[README.md](README.md).

## Déclenchement
Créer ou faire évoluer un endpoint, un DTO, un contrat d'événement ou l'API publique d'un module. Le contrat est conçu
avant l'implémentation.

## Informations nécessaires
- Consommateurs du contrat (frontend, autres services, partenaires) et leurs contraintes de compatibilité.
- Conventions existantes : style d'URL, modèle d'erreur, pagination, versionnement, documentation (OpenAPI…).
- Règles d'autorisation par opération et données exposées (sensibilité, propriété, tenant).

## Étapes
1. `[small+]` **Comprendre l'existant** — endpoints voisins, modèle d'erreur, configuration de sécurité, tests d'API.
2. `[standard+]` **Préciser le besoin** — cas d'usage, consommateurs, critères d'acceptation (`requirements-engineer`).
3. `[small+]` **Concevoir le contrat** — ressources, méthodes, codes de statut, erreurs, validation, pagination,
   autorisation par opération, compatibilité (`api-designer`, `ARC-CONTRACT-001`).
4. `[complex]` **Concevoir l'ensemble** — plusieurs composants ou services, versionnement, ADR (`feature-architect`).
5. `[standard+]` **Sécuriser** — validation des entrées, autorisation au niveau fonction, objet et propriété,
   exposition minimale des données (`secure-coding-guardian`, `SEC-INPUT-001`, `SEC-AUTHZ-001`, `SEC-AUTHZ-002`,
   `SEC-AUTHZ-004`).
6. `[small+]` **Implémenter** — avec la skill technologique du composant.
7. `[small+]` **Tester** — tests d'API du contrat, cas négatifs, matrice de refus d'accès (`test-engineer`,
   `TST-NEG-001`, `TST-AUTHZ-001`).
8. `[small+]` **Vérifier** — build, tests, cohérence de la documentation du contrat avec le code.
9. `[small+]` **Challenger** — appliquer avec `engineering-challenge` les angles retenus par le routage, sur le
   diff ; pour `complex`, aussi sur la conception avant d'implémenter. Traiter, ou faire accepter explicitement par
   l'utilisateur, toute observation `critical` ou `high` de confiance `high` ; aucun angle retenu : étape sans
   objet.
10. `[small+]` **Documenter** — documentation d'API à jour (`DOC-API-001`) ; à partir de `standard`, avec
   `documentation-engineer`.
11. `[small+]` **Clore** — compte rendu, compatibilité du contrat ; à partir de `standard`, avec `feature-completion`.

## Skills sollicitées
| Taille | Skills |
|---|---|
| `small` | `api-designer`, `test-engineer` |
| `standard` | `requirements-engineer`, `api-designer`, `secure-coding-guardian`, `test-engineer`, `documentation-engineer`, `feature-completion` |
| `complex` | `requirements-engineer`, `feature-architect`, `api-designer`, `secure-coding-guardian`, `test-engineer`, `documentation-engineer`, `feature-completion` |

Plus la skill technologique et les skills des signaux. Audit recommandé : `code-review` ; `security-audit` si un
signal de sécurité est présent.

Angles de challenge (`engineering-challenge`) : `complex` : `architecture`, `security`. S'y ajoutent ceux des signaux.

## Validations
- Contrat documenté et conforme au code ; changement compatible, ou incompatibilité décidée et versionnée.
- Chaque opération protégée a ses tests de refus (anonyme, mauvais rôle, mauvais propriétaire, autre tenant).
- Erreurs conformes au modèle existant, sans détail interne (`SEC-ERR-001`).

## Livrables
- Contrat (spécification ou code annoté), implémentation, tests d'API, documentation, compte rendu.

## Conditions de sortie
`READY_FOR_REVIEW` si le contrat, l'implémentation, les tests de refus et la documentation sont cohérents et
vérifiés. Un changement incompatible non décidé est `BLOCKED`.

## Intervention humaine
- Changement incompatible d'un contrat : décision explicite, version et information des consommateurs.
- Nouvelle exposition publique (endpoint anonyme, nouveau partenaire) : validation avant implémentation.
