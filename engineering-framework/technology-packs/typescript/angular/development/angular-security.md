# Guide de sécurité Angular

Écrire un frontend Angular qui ne crée pas de faille côté navigateur. Le navigateur n'est jamais une frontière de
confiance : l'autorisation et la validation restent au backend. Méthode générale :
`core/development/guides/secure-coding.md`.

## Versions
- Les protections de base (assainissement des liaisons, intercepteur XSRF d'`HttpClient`) concernent toute la plage
  du pack.
- Options plus récentes, à vérifier dans la documentation de la version du projet avant usage : `security.autoCsp`
  (configuration de l'espace de travail), validation des hôtes du rendu serveur (`allowedHosts`).
- **Version inconnue** : appliquer les règles générales ci-dessous, qui ne dépendent d'aucune API récente.

## Rendu de contenu (XSS)
- Les interpolations et liaisons de propriétés sont assainies selon leur contexte : HTML, style, URL. Une URL de
  ressource (`<script src>`, `<iframe src>`) ne peut pas être assainie : jamais de valeur non fiable à cet endroit
  (`SEC-XSS-001`).
- Éviter `[innerHTML]` ; s'il est indispensable, n'y mettre que du contenu dont la source et l'assainissement sont
  connus.
- `bypassSecurityTrustHtml`, `bypassSecurityTrustScript`, `bypassSecurityTrustStyle`, `bypassSecurityTrustUrl`,
  `bypassSecurityTrustResourceUrl` désactivent la protection : interdits sans revue de sécurité et approbation
  explicite, limités à une valeur précise et commentés (`NG-SEC-001`).
- Les API DOM du navigateur (`innerHTML` via `ElementRef`, `document.write`, `insertAdjacentHTML`) ne protègent de rien
  sans Trusted Types : passer par les gabarits.
- Ne jamais construire un gabarit en concaténant une entrée utilisateur ; compilation AOT en production ; ne pas
  générer de gabarit Angular côté serveur avec un moteur de gabarits.
- URL de redirection reçue (paramètre `returnUrl`…) : comparée à une liste autorisée ou limitée aux chemins internes
  du routeur, jamais affectée telle quelle à `window.location` (`SEC-INPUT-001`).

## CSP et Trusted Types (`NG-SEC-005`, `SEC-HDR-001`)
- Nonce : attribut `ngCspNonce` sur l'élément racine ou jeton `CSP_NONCE` ; un nonce unique par réponse, ce qui exige
  que la page HTML ne soit pas mise en cache telle quelle (CDN) ou que le nonce soit ajouté en bordure.
- `security.autoCsp` calcule les empreintes des scripts en ligne et ajoute une CSP en balise `<meta>` : il ne couvre
  que les scripts, n'est pas compatible avec le rendu serveur, et `frame-ancestors`, `report-uri` ou `sandbox` restent
  à placer dans un en-tête HTTP.
- Trusted Types : politique `angular` ; n'ajouter `angular#unsafe-bypass`, `angular#unsafe-jit` ou `angular#bundler`
  que si l'application en a besoin et que ce besoin est documenté.
- Les en-têtes sont posés par le serveur ou l'hébergement de production ; `angular.json` ne règle que le serveur de
  développement.

## XSRF (`NG-SEC-004`, `SEC-CSRF-001`)
- L'intercepteur d'`HttpClient` lit le cookie `XSRF-TOKEN` et envoie l'en-tête `X-XSRF-TOKEN` sur les requêtes
  modifiantes vers des URL relatives ou de même origine, jamais sur `GET` ni `HEAD`. Une API d'une autre origine ne
  reçoit pas l'en-tête : la configuration doit en tenir compte.
- `HttpClient` ne fait que la moitié client : le serveur émet le cookie et vérifie l'en-tête ; sans cela, la protection
  est inefficace. Noms alignés sur le backend (`withXsrfConfiguration`) ; `withNoXsrfProtection()` seulement si le
  backend n'utilise pas de credentials automatiques, décision documentée (voir le guide Spring Security du pack
  `java/spring-boot` si le backend est Spring).

## Authentification et jetons
- Guards de route et affichage conditionnel : confort d'utilisation, jamais contrôle d'accès ; toute donnée chargée
  doit rester sûre si le guard est contourné (`NG-SEC-002`, `SEC-AUTHZ-001`).
- Stockage des jetons : celui de la bibliothèque d'authentification et de la décision d'architecture du projet ; un
  jeton en `localStorage` est lisible par tout script injecté. Changer de stratégie de stockage est une décision
  d'architecture (ADR) soumise à approbation (`ARC-ADR-001`).
- Jamais de jeton dans une URL, un journal ou la console (`NG-SEC-003`, `SEC-DATA-001`).
- Un intercepteur qui ajoute `Authorization` vérifie l'origine de la requête : le jeton ne part jamais vers un tiers.

## Bundle, dépendances et tiers
- Tout ce qui est dans le bundle et les fichiers d'environnement est public : aucun secret durable ; source maps de
  production selon la politique du projet (`NG-SEC-003`, `SEC-SECRET-001`).
- Aucune dépendance ajoutée sans justification ; lockfile versionné ; vulnérabilités suivies (`MNT-DEPS-001`,
  `DSO-SCA-001`). Scripts tiers chargés depuis une source maîtrisée, avec intégrité quand c'est possible.

## Rendu serveur (si le projet l'utilise)
- Hôtes autorisés déclarés (`allowedHosts`, ou `NG_ALLOWED_HOSTS`) : une requête vers un nom d'hôte inconnu reçoit une
  erreur 400 ; ne faire confiance aux en-têtes de proxy que s'ils sont configurés comme tels.
- Aucun secret ni donnée d'un autre utilisateur dans l'état transféré au navigateur.

## Ce qui exige une approbation explicite
Ajouter un `bypassSecurityTrust*`, assouplir la CSP ou Trusted Types, désactiver XSRF, changer le stockage d'un jeton :
s'arrêter et demander ; faire relire par `security-audit` (`DSO-REVIEW-001`).

## Sources
Consultées le 2026-12-06 (documentation Angular v22).
- *Security* (contextes, assainissement, CSP, Trusted Types, XSRF, rendu serveur) :
  https://angular.dev/best-practices/security
- *Interceptors* : https://angular.dev/guide/http/interceptors
- OWASP Cheat Sheet Series : `Cross_Site_Scripting_Prevention_Cheat_Sheet`, `DOM_based_XSS_Prevention_Cheat_Sheet`,
  `Content_Security_Policy_Cheat_Sheet`, `Third_Party_Javascript_Management_Cheat_Sheet`, `NPM_Security_Cheat_Sheet`.
