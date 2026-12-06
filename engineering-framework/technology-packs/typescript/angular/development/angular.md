# Guide Angular

Composants, injection, état, gabarits, HTTP et formulaires. Sécurité : [`angular-security.md`](angular-security.md) ;
tests : [`angular-testing.md`](angular-testing.md) ; langage : [`typescript.md`](typescript.md).

## Versions
- **Plage du pack** : Angular 16 ou plus récent (`pack.yml`). **Support amont** lors de la rédaction : v22 active
  (publiée le 2026-06-03, support actif jusqu'en 2027-06, LTS jusqu'en 2028-06), v21 en LTS (jusqu'en 2027-06) ; les
  versions 2 à 20 ne sont plus supportées. Un projet en version 20 ou antérieure : le signaler (`MNT-VERSION-001`),
  sans migrer de sa propre initiative ; `ng update` passe une version majeure à la fois.
- **Cadence** : une version majeure tous les 12 mois à partir de la v22 (tous les 6 mois auparavant).
- **Fonctionnalités selon la version** (documentation actuelle) :

| Sujet | À savoir |
|---|---|
| composants standalone | par défaut depuis la v19 ; avant, `standalone` valait `false` |
| entrées et sorties à base de signals (`input()`, `output()`, `model()`) | recommandées pour les nouveaux projets ; `@Input` reste pris en charge |
| sans zone.js (*zoneless*) | par défaut à partir de la v21 ; en v20, `provideZonelessChangeDetection()` |
| `resource`, `httpResource`, Signal Forms (`@angular/forms/signals`) | stables depuis la v22.0 ; Signal Forms exige au moins la v21 |
| formulaires réactifs typés | depuis la v14 : toujours disponibles dans la plage du pack |
| Vitest | lanceur de tests par défaut des nouveaux projets ; Karma reste pris en charge |

- **Lire la version** : `@angular/core` dans `package.json` (version résolue dans le lockfile),
  `stack.frontend.angular_version` du profil. **Version inconnue** : inspecter le code (standalone, signals,
  zone.js) et suivre ce qui existe ; ne pas supposer la dernière version.

## Organisation
- Par fonctionnalité métier, pas par type technique (pas de dossiers `components/`, `services/`) ; noms de fichiers
  en minuscules séparées par des tirets, tests en `.spec.ts` ; éviter `utils.ts` ou `common.ts` génériques.
- Routes chargées à la demande (`loadComponent`, `loadChildren`) pour les fonctionnalités lourdes (`NG-PERF-001`).
- Pas d'import circulaire entre fonctionnalités ; dépendances orientées vers le partagé (`ARC-DEP-001`).

## Composants
- Présentation et interaction seulement ; la logique applicative dans des services ou façades ; une décision métier
  reste au backend (éligibilité, limite, approbation : le serveur décide, l'interface reflète) (`ARC-LAYER-001`).
- Membres utilisés uniquement par le gabarit en `protected` ; `readonly` sur les propriétés initialisées par Angular
  (`input`, `model`, `output`, requêtes).
- Liaisons `[class.x]` et `[style.y]` plutôt que `NgClass` et `NgStyle` ; gestionnaires nommés d'après l'action
  (`saveUserData`), pas d'après l'événement.
- Gabarits simples : une valeur dérivée est un `computed`, pas un appel de méthode coûteux répété.

## Injection de dépendances
- Le guide de style recommande `inject()` plutôt que l'injection par constructeur ; dans un code existant qui utilise
  le constructeur, suivre la convention locale (`MNT-CONSIST-001`).
- Services applicatifs `providedIn: 'root'` sauf portée volontairement limitée ; API de service étroites
  (`ARC-DESIGN-001`).

## État et signals
- `signal` pour l'état local, `computed` pour toute valeur dérivée, `linkedSignal` pour un état modifiable qui se
  réinitialise quand sa source change.
- `effect` en dernier recours : pas pour propager un état (risque d'erreurs `ExpressionChangedAfterItHasBeenChecked`,
  de boucles et de détections superflues) ; réservé aux effets externes (journalisation, stockage, bibliothèque de
  graphiques). `afterRenderEffect` pour un travail sur le DOM.
- Interopérabilité RxJS (`@angular/core/rxjs-interop`) : `toSignal` (valeur initiale explicite, contexte
  d'injection) ; `takeUntilDestroyed()` pour tout abonnement manuel, avec un `DestroyRef` hors contexte d'injection.
  Aucun abonnement sans fin de vie (`PERF-RES-001`).

## Gabarits
- `@for` avec un `track` sur un identifiant unique (`$index` seulement pour une liste statique) et un bloc `@empty`.
- `@switch` exhaustif : `@default never;` (assigner d'abord l'expression à un `@let` si c'est un appel de fonction ou
  de signal).
- Si le projet utilise encore `*ngIf` et `*ngFor`, ne pas mélanger les deux syntaxes dans un même composant ; la
  migration est une tâche séparée.
- Chaque écran qui charge des données traite chargement, vide, erreur et succès (`NG-STATE-001`).

## HTTP
- `provideHttpClient(withInterceptors([...]))` et intercepteurs fonctionnels (recommandés) ; une requête est
  immuable : la modifier par `req.clone(…)`.
- Contrats d'API explicites ; la réponse est validée avant usage (voir [`typescript.md`](typescript.md)) ; erreurs
  traduites en état d'erreur visible, sans détail technique pour l'utilisateur.
- Un intercepteur qui ajoute un jeton ne l'envoie qu'aux origines de l'API (voir
  [`angular-security.md`](angular-security.md)).

## Formulaires
- Formulaires réactifs typés : `nonNullable` ou `NonNullableFormBuilder`, `FormRecord` pour des clés dynamiques ; pas
  de `UntypedFormGroup` dans du code nouveau.
- Signal Forms seulement à partir de la v22 (stables) et si le projet les adopte.
- La validation côté client améliore l'expérience ; le serveur valide toujours (`SEC-INPUT-001`).

## Détection des changements
- Application sans zone.js : un changement d'état doit être notifié (signal lu dans le gabarit, `AsyncPipe`,
  `markForCheck`) ; `setValue` d'un formulaire réactif ne déclenche pas à lui seul de détection. Ne pas réintroduire
  zone.js ni de contournement à base de minuteries.
- Application avec zone.js : `ChangeDetectionStrategy.OnPush` selon la convention du projet et les mesures
  (`PERF-MEASURE-001`).

## Performance, accessibilité, textes
- Budgets de build suivis ; listes longues paginées ou virtualisées (`NG-PERF-001`, `PERF-FE-001`).
- Clavier, libellés, focus, contraste et sémantique des parcours critiques (`NG-A11Y-001`) ; textes visibles par le
  mécanisme i18n du projet (`NG-I18N-001`).

## Vérifier
Lint, vérification de types, tests, build du projet (`ng lint`, `ng test --no-watch`, `ng build` ou les scripts du
`package.json`), puis `python3 engineering-framework/tools/engstd.py gate --only 'angular.*'`. Rapporter les
commandes et leurs résultats ; ce qui n'est pas exécuté est `NOT_RUN`.

## Sources
Consultées le 2026-12-06 (documentation Angular v22).
- *Releases* et *Version compatibility* : https://angular.dev/reference/releases, https://angular.dev/reference/versions
- *Style guide* : https://angular.dev/style-guide
- Guides : `guide/components`, `guide/components/inputs`, `guide/signals`, `guide/signals/effect`,
  `guide/signals/linked-signal`, `guide/signals/resource`, `guide/templates/control-flow`, `guide/zoneless`,
  `guide/http/interceptors`, `guide/forms`, `guide/forms/typed-forms`, `guide/forms/signals/overview`,
  `ecosystem/rxjs-interop` (https://angular.dev/).
- Statut des API : https://angular.dev/api/core/resource, https://angular.dev/api/common/http/httpResource,
  https://angular.dev/api/forms/signals/form
