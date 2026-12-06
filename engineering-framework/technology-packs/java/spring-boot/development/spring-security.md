# Guide Spring Security

Écrire les règles d'accès, l'authentification et les protections navigateur avec Spring Security. Méthode générale :
`core/development/guides/secure-coding.md` ; matrice des tests de refus : section « Matrice de tests d'autorisation » de
`core/policies/security-policy.md`.

## Versions
- **Correspondance** : Spring Boot 3.x embarque Spring Security 6.x (la 6.5 est la dernière de la série) ; Spring Boot
  4.x embarque Spring Security 7.x. Version courante de la documentation lors de la rédaction : 7.2.
- **Passage de 6.x à 7.0** (guide de migration) : les modules Jackson de Spring Security passent à Jackson 3
  (`SecurityJacksonModules` remplace `SecurityJackson2Modules`) ; l'ancienne API d'accès (`AccessDecisionManager`,
  `AccessDecisionVoter`) part dans le module hérité `spring-security-access`. La documentation recommande d'appliquer
  d'abord les étapes de préparation de la 6.5.
- **Style à utiliser dans toute la plage** : DSL à lambdas (`http.authorizeHttpRequests(authorize -> …)`),
  `authorizeHttpRequests` plutôt que `authorizeRequests`, `@EnableMethodSecurity` plutôt que
  `@EnableGlobalMethodSecurity` (déprécié).
- **Version inconnue** : s'en tenir à ce style commun et le signaler ; vérifier toute API récente (par exemple
  `csrf.spa()`) dans la documentation de la version du projet avant de l'utiliser.

## Chaîne de filtres (`SecurityFilterChain`)
- Les règles sont évaluées dans l'ordre déclaré et seule la première qui correspond s'applique : du plus spécifique
  au plus général. La dernière règle est `anyRequest().authenticated()` ou, pour une liste blanche stricte,
  `anyRequest().denyAll()` (`SPRING-SEC-001`, `SEC-AUTHZ-001`).
- Aucun `permitAll()` large (`/**`, `/api/**`) ; chaque endpoint public est listé et justifié.
- Plusieurs chaînes : chacune avec un `securityMatcher` et un ordre explicite ; vérifier qu'aucune requête ne tombe
  dans une chaîne plus permissive que prévu.
- Spring Security autorise tous les types de dispatch par défaut : n'ouvrir `FORWARD` ou `ERROR`
  (`dispatcherTypeMatchers(…)`) que si l'application en a besoin.
- Endpoints de gestion (Actuator) dans une chaîne dédiée et protégée (`SPRING-SEC-003`, `SEC-AUTHZ-006`).

## Autorisation au niveau méthode
- `@EnableMethodSecurity` n'est pas activé par le starter : l'ajouter explicitement. `@PreAuthorize`, `@PostAuthorize`,
  `@PreFilter` et `@PostFilter` sont alors actifs ; `@Secured` et les annotations JSR-250 exigent une option et sont
  présentés comme hérités : préférer `@PreAuthorize` (`SPRING-SEC-002`).
- Chaque cas d'usage sensible vérifie la fonction, la propriété de l'objet et le tenant : par une expression qui
  appelle un bean d'autorisation (`@PreAuthorize("@documentAccess.canRead(#id, authentication)")`) ou par un contrôle
  explicite dans le service. Le bon rôle ne suffit pas (`SEC-AUTHZ-002`, `SEC-AUTHZ-003`).
- La sécurité de méthode repose sur des proxys : un appel interne (`this.autreMethode()`) n'est pas contrôlé. Placer
  le contrôle sur la méthode appelée depuis l'extérieur du bean.
- `@PostAuthorize` est déconseillé sur une méthode qui écrit en base, en particulier avec `@Transactional` : la
  modification serait déjà faite quand l'accès est refusé.
- Ne jamais révéler l'existence d'une ressource non visible : suivre la convention du projet (403 ou 404).

## Authentification
- Mécanismes du framework uniquement ; aucun filtre d'authentification maison sans revue de sécurité.
- Mots de passe locaux : `PasswordEncoderFactories.createDelegatingPasswordEncoder()` ; jamais `NoOpPasswordEncoder`
  (`SPRING-SEC-007`, `SEC-AUTHN-001`). Protection contre la force brute selon le profil (`SEC-AUTHN-002`).

## Resource server JWT
- Émetteur : `spring.security.oauth2.resourceserver.jwt.issuer-uri` (ou `jwk-set-uri`) ; audience : propriété
  `audiences` de Spring Boot si la version du projet la propose, sinon validateur explicite (`JwtClaimValidator` combiné
  par `DelegatingOAuth2TokenValidator`) (`SPRING-SEC-006`, `SEC-TOKEN-001`).
- Algorithmes : par défaut, seul `RS256` est accepté ; en déclarer d'autres explicitement (`jws-algorithms`), jamais
  de jeton non signé.
- Tolérance d'horloge : 60 secondes par défaut (`JwtTimestampValidator`) ; ne pas l'élargir sans raison.
- Conversion des autorités (`JwtAuthenticationConverter`) revue : préfixes, revendication source, rôles attendus.
- API purement à jeton : pas de session serveur (`SessionCreationPolicy.STATELESS`) ; durée de vie et révocation des
  jetons selon `SEC-SESS-001`.

## Protections navigateur
- **CSRF** : actif par défaut sur les méthodes non sûres. Avec une authentification par cookie, le conserver
  (`SPRING-SEC-004`, `SEC-CSRF-001`). Pour une SPA :
  - la documentation 7.x fournit `csrf.spa()` ;
  - sinon, `CookieCsrfTokenRepository.withHttpOnlyFalse()` et le gestionnaire de requête décrit dans la section SPA de
    la page CSRF de la version utilisée ;
  - les noms par défaut de `CookieCsrfTokenRepository` (cookie `XSRF-TOKEN`, en-tête `X-XSRF-TOKEN`) sont ceux
    qu'attend `HttpClient` d'Angular (`NG-SEC-004`).

  Désactiver CSRF n'est acceptable que si le backend ne reçoit aucun trafic de navigateur portant des credentials
  automatiques ; la décision est documentée et approuvée.
- **CORS** : un bean `CorsConfigurationSource` alimenté par la configuration de chaque environnement, activé par
  `http.cors(…)` ; jamais d'origine générique avec `allowCredentials(true)` ; pas de `@CrossOrigin` dispersés
  (`SPRING-SEC-005`, `SEC-CORS-001`).
- **En-têtes et cookies** : conserver les en-têtes de sécurité par défaut ; cookies de session `Secure`, `HttpOnly`,
  `SameSite` (`server.servlet.session.cookie.*`) (`SEC-HDR-001`, `SEC-COOKIE-001`).

## Ce qui exige une approbation explicite
Désactiver CSRF, élargir CORS, ajouter un `permitAll()`, relâcher une règle d'accès ou un validateur de jeton :
s'arrêter et demander, avec une exception de risque enregistrée si la décision est retenue (`DSO-EXC-001`). Faire
relire tout changement de sécurité par `security-audit` (`DSO-REVIEW-001`).

## Sources
Consultées le 2026-12-06 (documentation Spring Security 7.2).
- Référence Spring Security : `servlet/authorization/authorize-http-requests`, `servlet/authorization/method-security`,
  `servlet/exploits/csrf`, `servlet/oauth2/resource-server/jwt`, `features/authentication/password-storage`,
  `servlet/integrations/cors` (https://docs.spring.io/spring-security/reference/).
- *Migrating to 7.0* : https://docs.spring.io/spring-security/reference/migration/index.html
- Spring Boot 4.0, notes de version (versions embarquées) :
  https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes
- OWASP Cheat Sheet Series : `Authorization_Cheat_Sheet`, `Password_Storage_Cheat_Sheet`, `REST_Security_Cheat_Sheet`.
