# Guide TypeScript

Pratiques du langage pour le code frontend du pack `typescript/angular`. Complète
`core/development/principles/design.md` et `core/development/guides/secure-coding.md`.

## Versions
- **Plage du pack** : TypeScript 5.0 ou plus récent (`pack.yml`). En pratique, la version de TypeScript est imposée
  par celle d'Angular (tableau de compatibilité d'Angular) :

| Angular | TypeScript accepté |
|---|---|
| 22.x | `>=6.0.0 <6.1.0` |
| 21.x | `>=5.9.0 <6.0.0` |
| 20.2.x, 20.3.x | `>=5.8.0 <6.0.0` |
| 19.2.x | `>=5.5.0 <5.9.0` |
| 18.1.x, 18.2.x | `>=5.4.0 <5.6.0` |
| 17.3.x | `>=5.2.0 <5.5.0` |

- **TypeScript 7** (portage natif, publié en juillet 2026) n'est pas dans la plage d'Angular 22 : ne pas monter
  TypeScript au-delà de ce qu'accepte la version d'Angular du projet.
- **TypeScript 6.0** change des valeurs par défaut : `strict` vaut `true`, `module` vaut `esnext`, `target` vaut la
  version ECMAScript de l'année, `types` vaut `[]`. Il déprécie notamment `target: es5`, `--downlevelIteration` et
  `moduleResolution: node` (`node10`) ; TypeScript 7 ne prendra plus en charge les options dépréciées.
  `"ignoreDeprecations": "6.0"` masque les avertissements le temps d'une migration, pas durablement.
- **Lire la version** : `typescript` dans `package.json` (version résolue dans le lockfile),
  `stack.frontend.typescript_version` du profil. **Version inconnue** : s'en tenir aux constructions de TypeScript
  5.0 et le signaler.

## Options du compilateur
- Garder `strict` et les options strictes d'Angular (`strictTemplates`, `strictInjectionParameters`) déjà en place ;
  ne jamais les relâcher pour faire passer un changement (`NG-TS-001`).
- Options à envisager, à activer dans une tâche dédiée car elles révèlent des erreurs existantes :

| Option | Effet |
|---|---|
| `noUncheckedIndexedAccess` | ajoute `undefined` au type d'un accès par index non déclaré |
| `exactOptionalPropertyTypes` | interdit d'affecter `undefined` à une propriété optionnelle qui ne le déclare pas |
| `noImplicitOverride` | exige `override` sur une méthode redéfinie |
| `noPropertyAccessFromIndexSignature` | impose `obj["clé"]` pour une propriété issue d'une signature d'index |
| `noImplicitReturns`, `noFallthroughCasesInSwitch` | signalent un chemin sans retour et un `case` sans `break` |

## Données reçues
- Une réponse HTTP, un paramètre de route, une valeur de stockage local ou un message est non fiable : `unknown` à la
  frontière, puis validation à l'exécution avant de le traiter comme un type précis (`CQ-TYPE-001`,
  `SEC-INPUT-001`). Le type générique passé à `HttpClient` (`get<T>()`) est une affirmation, pas une vérification.
- Gardes de type (`value is T`) et validateurs déjà présents dans le projet plutôt qu'une assertion `as`. Jamais
  `any` ni `as any` pour faire disparaître une erreur (`NG-TS-001`).

## Modéliser
- États et résultats par unions discriminées (`{ status: 'loading' } | { status: 'error'; error: … } |
  { status: 'success'; data: … }`) et `switch` exhaustif avec une branche `default` qui affecte la valeur à `never` :
  un nouvel état oublié devient une erreur de compilation (`NG-STATE-001`).
- Unions de littéraux ou `enum` selon la convention du projet ; `erasableSyntaxOnly`, s'il est activé, interdit les
  `enum` et les propriétés de paramètre de constructeur.
- `readonly` et `ReadonlyArray` pour les données qui ne doivent pas changer ; `satisfies` pour vérifier un objet de
  configuration sans perdre son type littéral.

## Absence de valeur, nombres et dates
- `??` plutôt que `||` quand `0`, `''` ou `false` sont des valeurs valides ; chaînage optionnel `?.` sans masquer une
  donnée qui devrait être présente.
- `number` est un flottant binaire : pas d'arithmétique sur des montants transmis en chaînes décimales ; utilitaire
  décimal existant du projet (`NG-MONEY-001`, `CQ-MONEY-001`).
- Dates échangées en ISO 8601 avec décalage horaire ; affichage par les pipes Angular ou `Intl`, selon la locale.

## Asynchrone et sécurité du langage
- Toute promesse est attendue ou son erreur traitée ; pas de promesse flottante (règle de lint si le projet la
  configure). Erreurs remontées vers un état d'erreur visible, pas avalées (`CQ-ERR-001`).
- Jamais `eval`, `new Function` ni `setTimeout` avec une chaîne (`SEC-INJ-002`).
- Aucun secret dans le code : tout ce qui est compilé dans le bundle est public (`NG-SEC-003`).

## Sources
Consultées le 2026-12-06.
- Angular, *Version compatibility* : https://angular.dev/reference/versions
- TypeScript, *TSConfig Reference* : https://www.typescriptlang.org/tsconfig/
- TypeScript, *TypeScript 6.0* (notes de version) :
  https://www.typescriptlang.org/docs/handbook/release-notes/typescript-6-0.html
- TypeScript, blog officiel (annonces 6.0, 7.0 et 7.1) : https://devblogs.microsoft.com/typescript/
- OWASP Cheat Sheet Series : `JavaScript_and_TypeScript_Security_Cheat_Sheet`.
