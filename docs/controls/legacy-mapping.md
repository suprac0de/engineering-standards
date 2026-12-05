# Correspondance des règles 1.x avec le catalogue 2.0

Chaque règle normative de la dernière version 1.x (commit `5d7ef8a`) est rattachée ici aux contrôles 2.0 qui la
reprennent. Une règle sans contrôle dédié est signalée, avec l'endroit où la recommandation est conservée. Les
fichiers 1.x correspondants sont, en 2.x, des redirections vers leur nouvel emplacement.

Lecture : « partiel » signifie que le contrôle couvre l'essentiel de la règle, mais pas chacun de ses éléments.

## `policies/security-policy.md` — contrôles obligatoires

| Règle 1.x | Contrôles 2.0 | Remarque |
|---|---|---|
| 1. Autorisation côté serveur pour chaque opération protégée, propriété des objets, frontières de tenant | `SEC-AUTHZ-001`, `SEC-AUTHZ-002`, `SEC-AUTHZ-003` | |
| 2. Refus par défaut, moindre privilège, endpoints publics explicites | `SEC-AUTHZ-001`, `SPRING-SEC-001` | |
| 3. Validation des entrées aux frontières de confiance, listes blanches | `SEC-INPUT-001` | |
| 4. Accès base de données paramétré, pas de SQL/HQL concaténé | `SEC-INJ-001`, `SPRING-SEC-008` | |
| 5. Hachage des mots de passe par un encodeur dédié, jamais de chiffrement réversible | `SEC-AUTHN-001`, `SPRING-SEC-007` | |
| 6. Secrets externalisés (coffre ou injection protégée) | `SEC-SECRET-001`, `SEC-SECRET-002` | |
| 7. TLS en transit ; chiffrement au repos selon la classification | `SEC-TLS-001`, `SEC-DATA-002` | partiel : le chiffrement au repos est un niveau de protection consigné dans l'inventaire (`SEC-DATA-002`), pas un contrôle dédié |
| 8. Cookies, sessions et jetons : expiration, rotation ou révocation, conception CSRF | `SEC-COOKIE-001`, `SEC-SESS-001`, `SEC-TOKEN-001`, `SEC-CSRF-001` | |
| 9. En-têtes de sécurité, politiques CORS et CSP restrictives et testées | `SEC-HDR-001`, `SEC-CORS-001`, `NG-SEC-005` | |
| 10. Contrôles d'upload : autorisation, taille et type, inspection, stockage non exécutable, en-têtes de téléchargement | `SEC-FILE-001` | |
| 11. Aucune donnée sensible, aucun jeton ni mot de passe dans les journaux | `SEC-LOG-001` | |
| 12. Analyse des dépendances, conteneurs et configuration avant release | `DSO-SCA-001`, `DSO-CONTAINER-001`, `DSO-IAC-001` | |
| 13. Événements d'audit de sécurité, protégés, avec politique de rétention | `SEC-AUDIT-001`, `OBS-PROTECT-001` | |
| 14. Réponses d'erreur sans trace de pile, secret, SQL, chemin ni topologie | `SEC-ERR-001`, `SPRING-ERR-001` | |
| 15. Limitation de débit et anti-abus (authentification, endpoints coûteux, flux sensibles) | `SEC-RATE-001`, `SEC-AUTHN-002` | |

### Matrice de tests d'autorisation et exceptions

| Règle 1.x | Contrôles 2.0 | Remarque |
|---|---|---|
| Matrice : anonyme, sans rôle, mauvais propriétaire, mauvais tenant, ressource absente, identifiant falsifié, administrateur, identifiants révoqués ou expirés | `TST-AUTHZ-001`, `SPRING-TEST-001` | la matrice est reprise dans `core/policies/security-policy.md` |
| Exceptions de risque : exigence, motif, périmètre, contrôle compensatoire, responsable, approbateur, expiration, ticket | `DSO-EXC-001` | format outillé : `project/exceptions.yml` (schéma `exceptions.schema.json`) |

## `policies/quality-policy.md`

| Règle 1.x | Contrôles 2.0 | Remarque |
|---|---|---|
| Règles métier dans le domaine ou l'application, pas dans les contrôleurs ni les composants | `ARC-LAYER-001` | |
| Frontières de modules et sens des dépendances explicites | `ARC-BOUND-001`, `ARC-LAYER-001` | vérifiable par `engstd fitness` |
| Pas de dépendance circulaire ni d'accès caché à la base d'un autre module | `ARC-DEP-001`, `ARC-DATA-001` | |
| ADR pour les choix structurants | `ARC-ADR-001` | |
| Conceptions simples et observables plutôt qu'abstractions spéculatives | `ARC-SIMPLE-001` | |
| SOLID et conception objet appliqués à bon escient, composition plutôt qu'héritage | `ARC-DESIGN-001` | |
| Petites classes et fonctions cohésives, noms clairs, contrats explicites | `CQ-SIZE-001` | |
| Pas de code mort, de TODO inexpliqué, de règle métier dupliquée ni de `catch` qui ignore | `CQ-DEAD-001`, `CQ-DUP-001`, `CQ-ERR-001` | |
| Éviter `Object`, les conversions non vérifiées et `any` hors interopérabilité documentée | `CQ-TYPE-001`, `NG-TS-001` | |
| Modèle d'erreur cohérent et journalisation structurée | `CQ-ERR-001`, `OBS-LOG-001` | |
| Invariants métier et hypothèses de sécurité non évidents documentés | `DOC-SEC-001` | |
| Tests déterministes, isolés, significatifs ; comportement observable et cas d'échec | `TST-QUAL-001`, `TST-NEG-001` | |
| Tests unitaires du domaine, d'intégration, d'API et de bout en bout | `TST-UNIT-001`, `TST-INT-001`, `TST-AUTHZ-001`, `TST-E2E-001` | |
| La couverture est un signal ; seuils selon le risque, chemins critiques testés | `TST-COV-001` | |
| Pas de test ignoré ou instable sans ticket, responsable et échéance | `TST-QUAL-001` | |
| SLO issus du besoin métier, pas de seuil universel | `PERF-SLO-001` | |
| Mesurer avant d'optimiser | `PERF-MEASURE-001` | |
| Plans de requête, index, N+1, pagination, taille des réponses, cache, pools, budgets frontend | `PERF-DB-001`, `PERF-RES-001`, `PERF-FE-001` | |
| Tests de charge réalistes pour les systèmes critiques | `PERF-LOAD-001` | |

## `checklists/backend.md`

| Règle 1.x | Contrôles 2.0 |
|---|---|
| Versions Spring Boot / Security et état du support consignés | `MNT-VERSION-001` |
| SecurityFilterChain revue, refus par défaut, ordre des règles | `SPRING-SEC-001` |
| Méthodes et cas d'usage sensibles protégés | `SPRING-SEC-002` |
| Propriété des objets et isolation des tenants côté serveur | `SEC-AUTHZ-002`, `SEC-AUTHZ-003` |
| Authentification, validation des jetons et rotation des clés | `SEC-TOKEN-001`, `SPRING-SEC-006` |
| Décision CSRF documentée selon le transport des identifiants | `SEC-CSRF-001`, `SPRING-SEC-004` |
| Liste CORS minimale, politique d'identifiants sûre | `SEC-CORS-001`, `SPRING-SEC-005` |
| Validation des DTO de requête et invariants du domaine | `SEC-INPUT-001`, `SEC-AUTHZ-004` |
| SQL/JPQL paramétré | `SEC-INJ-001`, `SPRING-SEC-008` |
| Upload, SSRF, redirections, désérialisation, traversée de chemin | `SEC-FILE-001`, `SEC-SSRF-001`, `SEC-DESER-001` (partiel : pas de contrôle dédié aux redirections ouvertes ni à la traversée de chemin hors upload ; point conservé dans la checklist du pack Spring Boot) |
| Endpoints Actuator minimaux et protégés | `SPRING-SEC-003`, `SEC-CONF-001` |
| Réponses d'erreur sans fuite | `SEC-ERR-001`, `SPRING-ERR-001` |
| Journaux expurgés | `SEC-LOG-001` |
| Délais, tentatives bornées, pools, arrêt gracieux | `REL-TIMEOUT-001`, `PERF-RES-001`, `SPRING-OPS-001`, `REL-SHUTDOWN-001` |
| Index, plans de requête, N+1, pagination | `PERF-DB-001` |
| Migrations testées, retour arrière documenté | `TST-MIG-001`, `REL-ROLLBACK-001` |
| Tests unitaires, d'intégration, de sécurité et d'API réussis | `TST-UNIT-001`, `TST-INT-001`, `SPRING-TEST-001` |

## `checklists/frontend.md`

| Règle 1.x | Contrôles 2.0 |
|---|---|
| Versions Angular / TypeScript et état du support consignés | `MNT-VERSION-001` |
| Mode strict TypeScript ou exceptions documentées | `NG-TS-001`, `CQ-TYPE-001` |
| Le backend reste l'autorité pour l'authentification et l'autorisation | `NG-SEC-002`, `SEC-AUTHZ-001` |
| Aucun secret ni identifiant privilégié dans le bundle | `NG-SEC-003` |
| Stockage des jetons ou de la session selon le modèle de menace, pas de jeton dans les URL | `NG-SEC-003`, `SEC-DATA-001` |
| Pas d'API DOM non sûre ni de `bypassSecurityTrust` non revu | `NG-SEC-001`, `SEC-XSS-001` |
| Build de production AOT | `CQ-BUILD-001` (partiel : l'AOT est le défaut des versions supportées ; vérifié par le build de production) |
| CSP et Trusted Types envisagés et testés sur l'hébergement réel | `NG-SEC-005`, `SEC-HDR-001` |
| Intégration XSRF client et serveur vérifiée avec authentification par cookie | `NG-SEC-004`, `SEC-CSRF-001` |
| Réponses d'API validées à l'exécution quand la frontière l'exige | `CQ-TYPE-001`, `NG-TS-001` |
| Erreurs et télémétrie sans donnée sensible | `SEC-LOG-001`, `NG-STATE-001` |
| Chargement différé et budgets de bundle | `NG-PERF-001`, `PERF-FE-001` |
| Clavier, focus et accessibilité des parcours critiques | `NG-A11Y-001` |
| Tests unitaires, de composants, de services et E2E critiques réussis | `TST-UNIT-001`, `TST-E2E-001` |

## `checklists/production.md`

| Règle 1.x | Contrôles 2.0 |
|---|---|
| Commit, version, artefact et environnement confirmés | `DSO-PROV-001` |
| Build, tests, lint et analyse statique réussis | `CQ-BUILD-001`, `TST-UNIT-001`, `CQ-LINT-001`, `DSO-SAST-001` |
| Analyses SCA, secrets, conteneurs et IaC revues | `DSO-SCA-001`, `SEC-SECRET-001`, `DSO-CONTAINER-001`, `DSO-IAC-001` |
| Aucun finding critique ou élevé sans exception autorisée | `DSO-EXC-001` (et calcul du verdict par le moteur) |
| Tests d'autorisation négatifs, y compris inter-utilisateurs et inter-tenants | `TST-AUTHZ-001` |
| Configuration et secrets chargés depuis une source approuvée | `REL-CONF-001`, `SEC-SECRET-002` |
| Mode debug, identifiants de développement et endpoints de gestion inutiles désactivés | `SEC-CONF-001` |
| TLS, cookies, CORS, CSP et en-têtes vérifiés sur l'endpoint déployé | `SEC-TLS-001`, `SEC-COOKIE-001`, `SEC-CORS-001`, `SEC-HDR-001`, `DSO-DAST-001` |
| Migrations et compatibilité des données validées | `TST-MIG-001` |
| Restauration des sauvegardes et plan de retour arrière vérifiés | `REL-BACKUP-001`, `REL-ROLLBACK-001` |
| Supervision, alertes, journaux et procédures d'exploitation prêts | `OBS-METRIC-001`, `OBS-LOG-001`, `OBS-RUNBOOK-001` |
| Performance et capacité conformes aux SLO | `PERF-SLO-001`, `PERF-LOAD-001` |
| Approbations métier, technique et de release enregistrées | `DSO-REVIEW-001` (approbations outillées : `project/approvals.yml`) |

## `backend-spring/README.md`

| Règle 1.x | Contrôles 2.0 |
|---|---|
| Couches API, application, domaine, infrastructure, sécurité | `ARC-LAYER-001`, `SPRING-TX-001` |
| Politique d'authentification et d'autorisation explicite, sans contrôles dispersés | `SEC-AUTHZ-001`, `SEC-AUTHZ-005` |
| SecurityFilterChain, refus par défaut, sécurité au niveau méthode, propriété des objets | `SPRING-SEC-001`, `SPRING-SEC-002`, `SEC-AUTHZ-002` |
| JWT : signature, émetteur, audience, expiration, algorithmes, rotation | `SEC-TOKEN-001`, `SPRING-SEC-006` |
| CSRF décidé selon le transport des identifiants, jamais désactivé par réflexe | `SEC-CSRF-001`, `SPRING-SEC-004` |
| CORS restreint ; jamais d'origine générique avec identifiants | `SEC-CORS-001`, `SPRING-SEC-005` |
| Actuator restreint et protégé | `SPRING-SEC-003` |
| Désérialisation, upload, redirections, SSRF, traversée, affectation de masse | `SEC-DESER-001`, `SEC-FILE-001`, `SEC-SSRF-001`, `SEC-AUTHZ-004` (partiel, comme pour la checklist backend) |
| Signatures et anti-rejeu des webhooks | `SEC-WEBHOOK-001` |
| Gestion d'erreur sûre, journaux structurés avec identifiant de corrélation | `SPRING-ERR-001`, `OBS-LOG-001` |
| Requêtes paramétrées | `SEC-INJ-001` |
| Transactions dans la couche application | `SPRING-TX-001` |
| Isolation, verrous, tentatives et idempotence des flux concurrents | `REL-IDEMP-001` |
| Index d'après les requêtes réelles, plans, N+1, pagination bornée | `PERF-DB-001` |
| Migrations traitées comme du code de production, retour arrière | `TST-MIG-001`, `REL-ROLLBACK-001` |
| Configuration externalisée et validée au démarrage | `REL-CONF-001` |
| Sondes de santé fidèles, sans fuite | `REL-HEALTH-001` |
| Délais, tentatives avec backoff et gigue, coupe-circuit justifiés | `REL-TIMEOUT-001` |
| Pools de connexions et d'exécution bornés | `PERF-RES-001`, `SPRING-OPS-001` |
| Arrêt gracieux, métriques, traces, journaux sans étiquette sensible | `REL-SHUTDOWN-001`, `OBS-METRIC-001`, `SEC-LOG-001` |
| Restauration des sauvegardes testée | `REL-BACKUP-001` |

## `frontend-angular/README.md`

| Règle 1.x | Contrôles 2.0 | Remarque |
|---|---|---|
| Organisation par fonctionnalité métier quand c'est adapté | — | recommandation conservée dans le README du pack Angular |
| Composants pour la présentation, services ou façades pour le comportement | `ARC-LAYER-001` | |
| Contrats d'API explicites, pas d'autorité métier dupliquée dans le navigateur | `ARC-CONTRACT-001`, `NG-SEC-002` | |
| Chargement différé des routes, propriété de l'état explicite | `NG-PERF-001`, `NG-STATE-001` | |
| Pas de composants géants, d'imports circulaires ni d'état global mutable partagé | `CQ-SIZE-001`, `ARC-DEP-001` | partiel : l'état global mutable reste une recommandation du README du pack |
| Les guards de route ne sont pas des contrôles d'autorisation | `NG-SEC-002` | |
| Données d'API, paramètres d'URL, stockage local et saisies non fiables | `SEC-INPUT-001`, `CQ-TYPE-001` | |
| Pas de manipulation directe du DOM, `innerHTML` ou `bypassSecurityTrust*` sans revue | `NG-SEC-001` | |
| AOT en production | `CQ-BUILD-001` | partiel, comme pour la checklist frontend |
| CSP et Trusted Types | `NG-SEC-005` | |
| XSRF : l'aide du client ne suffit pas, validation serveur | `NG-SEC-004` | |
| Pas de secret dans le bundle ni les source maps ; pas de jeton dans les URL ; stockage protégé | `NG-SEC-003` | |
| Pas de jeton, de donnée personnelle ni de charge sensible dans les journaux | `SEC-LOG-001`, `NG-SEC-003` | |
| `strict` et options strictes de TypeScript | `NG-TS-001` | |
| `unknown` plutôt que `any` aux frontières ; les types ne sont pas une validation | `NG-TS-001`, `CQ-TYPE-001` | |
| Unions discriminées pour l'état et les résultats d'API | `NG-STATE-001` | partiel : proposé comme remédiation |
| Budgets de bundle, chargement différé des fonctionnalités lourdes | `NG-PERF-001`, `PERF-FE-001` | |
| Abonnements inutiles et fuites mémoire évités ; OnPush ou signals selon les mesures | `PERF-MEASURE-001` | partiel : recommandation conservée dans le README du pack |
| Pagination ou virtualisation des grands ensembles | `NG-PERF-001`, `PERF-FE-001` | |
| Clavier, libellés, focus, contraste, lecteurs d'écran | `NG-A11Y-001` | |

## Contrôles sans équivalent dans les documents normatifs 1.x

Nouveaux en 2.0, ou issus de consignes qui n'existaient que dans les skills 1.x : `ARC-NAME-001`, `CQ-FMT-001`,
`CQ-MONEY-001`, `DOC-API-001`, `DOC-OPS-001`, `DOC-PROFILE-001`, `DOC-README-001`, `DSO-CI-001`, `DSO-PIPE-001`,
`DSO-SBOM-001`, `MNT-CONSIST-001`, `MNT-DEBT-001`, `MNT-DEPS-001`, `NG-I18N-001`, `NG-MONEY-001`, `REL-FAIL-001`,
`SEC-AUTHZ-006`, `SEC-BIZ-001`, `SEC-CRYPTO-001`, `SEC-INJ-002`, `SEC-REQ-001`, `SEC-THREAT-001`,
`SPRING-MONEY-001`, `TST-REG-001`, ainsi que les contrôles des profils d'architecture (`MONO-`, `MODMONO-`,
`MSVC-`, `HYB-`, `SLS-`).

## Documents de procédure 1.x

Les procédures (`audits/*.md`), modèles (`templates/*.md`), le guide d'architecture (`architecture/decision-guide.md`)
et les commandes de quality gates (`quality-gates/*.md`) ne portaient pas d'exigence propre : ils sont remplacés par
`core/audits/`, `core/templates/`, `architecture-profiles/` et `core/quality-gates/`, qui citent les contrôles
ci-dessus. Les anciens verdicts sont mis en correspondance dans le
[guide de migration](../getting-started/migration-1.x-to-2.0.md#5-nouveau-vocabulaire).
