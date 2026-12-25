# Exemples

Six tâches courantes, avec la demande à écrire, la sélection du routage et ce qui se passe ensuite.

Les sélections sont celles que calcule `engstd route` ; un test du dépôt vérifie qu'elles restent exactes. Les
déroulés décrivent le workflow prévu : ce ne sont pas des enregistrements de session, et le modèle peut s'en écarter.

## 1. Développer une nouvelle API Spring Boot

> /development-workflow Ajoute un endpoint qui liste les factures du client connecté, avec pagination.

```bash
python3 engineering-framework/tools/engstd.py route --type api --size standard --signal api-endpoint,multi-tenant --component backend
```

| Sélection | |
|---|---|
| Skills | `requirements-engineer`, `api-designer`, `secure-coding-guardian`, `test-engineer`, `documentation-engineer`, `feature-completion` |
| Skill technologique | `spring-boot-baseline` |
| Angles | `security` |
| Agents proposés | `verification-runner` |
| Audits recommandés | `code-review`, `security-audit` |

Le signal `multi-tenant` est retenu parce que chaque client ne doit voir que ses factures (propriété des objets),
même si l'application n'a qu'un seul tenant.

1. Les critères d'acceptation vous sont soumis : ordre de tri, taille maximale d'une page, réponse si le client n'a
   aucune facture. **Vous les confirmez.**
2. Le contrat est conçu avant le code : codes de statut, format d'erreur, règle d'accès.
3. Le code filtre les factures par client **côté serveur** (`SEC-AUTHZ-002`) : le client vient de la session, pas d'un
   paramètre.
4. Les tests couvrent l'accès aux factures d'un autre client et les paramètres invalides.
5. L'angle `security` relit le diff. Le compte rendu liste les commandes exécutées et les vérifications `NOT_RUN`.
6. Vous demandez `/code-review` et `/security-audit` dans une autre session.

## 2. Ajouter une fonctionnalité Angular

> /development-workflow Ajoute un filtre par statut à la liste des commandes.

```bash
python3 engineering-framework/tools/engstd.py route --type feature --size standard --signal frontend-feature --component frontend
```

| Sélection | |
|---|---|
| Skills | `requirements-engineer`, `feature-architect`, `test-engineer`, `feature-completion` |
| Skill technologique | `angular-baseline` |
| Angles | aucun |
| Agents proposés | `verification-runner` |
| Audits recommandés | `code-review` |

1. Les questions utiles sont posées d'abord : filtre conservé au rechargement, statuts disponibles, texte affiché sans
   résultat. **Vous confirmez les critères.**
2. La conception suit la gestion d'état déjà présente dans le projet, sans nouvelle bibliothèque.
3. Le code gère les états de chargement, d'erreur et de liste vide, et reste utilisable au clavier (`NG-A11Y-001`).
4. Les tests vérifient ce que voit l'utilisateur.

Si le filtre demande un nouveau paramètre d'API, la tâche touche aussi le backend : elle est reclassée avec le signal
`api-endpoint`.

## 3. Corriger un bug

> /development-workflow Le total d'une commande est faux quand deux remises s'appliquent.

```bash
python3 engineering-framework/tools/engstd.py route --type bug-fix --size small --component backend
```

| Sélection | |
|---|---|
| Skills | `test-engineer` |
| Skill technologique | `spring-boot-baseline` |
| Angles | aucun |
| Agents proposés | aucun |
| Audits recommandés | aucun |

1. Un test reproduit l'erreur et **échoue** (`TST-REG-001`). Sans reproduction possible, la cause reste une hypothèse
   et vous décidez de la suite.
2. La cause racine est corrigée par le plus petit changement possible.
3. Le test passe, les autres aussi. Le compte rendu donne la cause, la correction et le test.

Si le même défaut existe ailleurs, il est signalé, pas corrigé sans votre accord. Aucun audit n'est recommandé pour une
correction `small`, mais la revue habituelle de votre équipe reste utile.

## 4. Refactoriser un service

> /development-workflow Découpe OrderService, devenu trop gros, sans changer son comportement.

```bash
python3 engineering-framework/tools/engstd.py route --type refactoring --size standard --component backend
```

| Sélection | |
|---|---|
| Skills | `test-engineer`, `feature-completion` |
| Skill technologique | `spring-boot-baseline` |
| Angles | `design` |
| Agents proposés | `verification-runner` |
| Audits recommandés | `code-review` |

1. Le périmètre et les comportements à préserver sont annoncés. **Vous les confirmez.**
2. Les tests existants doivent être verts. Les comportements non couverts reçoivent d'abord des tests de
   caractérisation.
3. Le code est transformé par petites étapes, qui compilent et passent les tests.
4. L'angle `design` cherche les abstractions inutiles et le couplage introduit.

Si le découpage déplace des frontières de modules, la taille devient `complex` : conception à valider, angle
`architecture` et `architecture-review` s'ajoutent.

## 5. Modifier un schéma de base de données

> /development-workflow Rends obligatoire le numéro de téléphone des clients.

```bash
python3 engineering-framework/tools/engstd.py route --type database --size standard --signal database-migration --component backend
```

| Sélection | |
|---|---|
| Skills | `database-engineer`, `test-engineer`, `documentation-engineer`, `feature-completion` |
| Skill technologique | `spring-boot-baseline` |
| Angles | `performance`, `tests` |
| Agents proposés | `verification-runner` |
| Audits recommandés | `code-review`, `architecture-review` |

1. La première question porte sur les données : que faire des clients sans téléphone ? **Vous décidez.**
2. Le déploiement est prévu en plusieurs temps : remplir les valeurs manquantes, adapter l'application, puis ajouter
   la contrainte. L'ancienne version de l'application continue ainsi de fonctionner.
3. La migration est un **nouveau** fichier. Une migration déjà appliquée n'est pas modifiée.
4. Elle est testée sur une base vierge et sur une base représentative (`TST-MIG-001`).
5. Le retour arrière et les verrous possibles sont documentés (`REL-ROLLBACK-001`).

Une étape qui supprime des données attend toujours votre accord explicite.

## 6. Ajouter une fonctionnalité nécessitant une authentification

> /development-workflow Ajoute la connexion par SSO, côté API et côté Angular.

```bash
python3 engineering-framework/tools/engstd.py route --type feature --size complex --signal authentication --component backend --component frontend
```

| Sélection | |
|---|---|
| Skills | `requirements-engineer`, `feature-architect`, `secure-coding-guardian`, `test-engineer`, `documentation-engineer`, `feature-completion` |
| Skill technologique | `spring-boot-baseline`, `angular-baseline` |
| Angles | `architecture`, `security`, `design`, `tests` |
| Agents proposés | `engineering-challenger`, `verification-runner` |
| Audits recommandés | `code-review`, `security-audit` |

1. Les exigences sont précisées : fournisseur d'identité, durée de session, déconnexion, rôles. **Vous les validez.**
2. La conception compare les options et identifie les menaces (`SEC-THREAT-001`). Un ADR enregistre la décision.
   **Vous la validez avant tout code.**
3. Les quatre angles sont appliqués à la conception, puis au diff, chacun par un agent en lecture seule.
4. Les règles d'accès sont appliquées côté serveur ; les guards Angular ne servent qu'à l'affichage.
5. Les tests couvrent les jetons expirés, falsifiés ou destinés à une autre application.
6. La tâche se termine en `READY_FOR_REVIEW`, pas en « sécurisée ». `/security-audit` est mené par quelqu'un d'autre
   avant la fusion.

## Et pour une petite modification ?

> Corrige la faute dans le titre de l'écran des commandes.

Aucune skill à appeler : le fichier est corrigé, le diff relu, et les vérifications non exécutées sont signalées.
