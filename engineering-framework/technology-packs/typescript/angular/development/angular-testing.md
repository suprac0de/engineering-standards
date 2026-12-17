# Guide des tests Angular

Écrire les tests d'un frontend Angular. Méthode générale (niveaux, cas négatifs, non-régression, rapport) :
`core/development/guides/testing.md`.

## Versions
- **Lanceur** : la documentation actuelle utilise Vitest (avec jsdom) pour les nouveaux projets ; Karma reste pris en
  charge, et la documentation qualifie d'expérimentale la migration d'un projet existant vers Vitest. Utiliser le
  lanceur du projet ; changer de lanceur est une tâche dédiée.
- **Sans zone.js** (par défaut à partir de la v21) : `TestBed` utilise la détection des changements sans zone.js ;
  attendre la stabilité avec `await fixture.whenStable()` plutôt que d'enchaîner les `fixture.detectChanges()`.
- **Temps simulé** : la documentation actuelle ne recommande plus `fakeAsync` et renvoie aux minuteries simulées de
  Vitest (`vi.useFakeTimers()`) ; dans un projet Jasmine ou Karma, suivre les tests existants.
- **Version inconnue** : lire le script `test` du `package.json` et la configuration de test d'`angular.json`, puis
  suivre les tests voisins.

## Quoi tester
| Élément | Ce qui est vérifié | Contrôles |
|---|---|---|
| composant | comportement visible : rendu selon les entrées, interactions, sorties émises, états chargement, vide, erreur et succès | `NG-STATE-001`, `TST-NEG-001` |
| service, façade | logique, appels HTTP émis, traitement des erreurs | `TST-UNIT-001` |
| intercepteur | en-têtes ajoutés seulement aux bonnes origines, erreurs traduites | `NG-SEC-003` |
| guard | redirection attendue ; le refus réel reste testé côté backend | `NG-SEC-002` |
| formulaire | validations, valeurs soumises, messages d'erreur | `TST-NEG-001` |
| parcours critique | de bout en bout, avec l'outil du projet | `TST-E2E-001` |

Tester le comportement, pas les détails d'implémentation (méthodes privées, structure interne du DOM).

## Composants
- `TestBed.createComponent`, puis `fixture.componentRef.setInput('nom', valeur)` pour les entrées ;
  `await fixture.whenStable()` avant les vérifications.
- Interactions par le DOM (`DebugElement.triggerEventHandler`, événements natifs) ; harnais de composants du CDK
  quand ils existent (Angular Material, composants du projet) : moins fragiles qu'un sélecteur CSS.
- `TestBed.overrideComponent` pour isoler d'un enfant lourd ; ne pas désactiver la vérification des gabarits pour
  faire passer un test.

## HTTP et routage
- `provideHttpClient(…)` **avant** `provideHttpClientTesting()` (l'ordre inverse peut casser les tests), puis
  `HttpTestingController` : `expectOne` (URL complète, paramètres compris), `flush`, erreur serveur par
  `flush(corps, { status, statusText })`, erreur réseau par `req.error(new ProgressEvent('error'))`, et `verify()`
  après chaque test.
- Intercepteurs testés avec `withInterceptors([...])`, y compris le cas « requête vers un tiers sans jeton ».
- Routage : `provideRouter` et `RouterTestingHarness`.

## Fiabilité des tests
- Aucun appel réseau réel ni minuterie réelle ; aucun ordre d'exécution supposé ; données de test locales au test
  (`TST-QUAL-001`).
- Une correction d'anomalie s'accompagne d'un test qui échoue sans elle (`TST-REG-001`).
- Seuil de couverture du projet respecté pour le nouveau code, sans exception (`TST-COV-001`).
- Ne jamais désactiver (`xit`, `.skip`), supprimer ni affaiblir un test en échec pour obtenir un build vert.

## Exécuter et rapporter
- En intégration continue : `ng test --no-watch --no-progress` (ou le script `test` du projet), puis
  `python3 engineering-framework/tools/engstd.py gate --only 'angular.*'` après installation des dépendances.
- Les tests Karma exigent un navigateur : sans navigateur, le résultat est une erreur ou `NOT_RUN`, jamais un succès.
- Rapporter les commandes exactes, le nombre de tests exécutés, en échec et ignorés.

## Sources
Consultées le 2026-12-06 (documentation Angular v22).
- *Testing* et *Migrating to Vitest* : https://angular.dev/guide/testing,
  https://angular.dev/guide/testing/migrating-to-vitest
- *Component testing scenarios* : https://angular.dev/guide/testing/components-scenarios
- *Component harnesses* : https://angular.dev/guide/testing/component-harnesses-overview
- *Testing requests* (HttpClient) : https://angular.dev/guide/http/testing
- *Zoneless* : https://angular.dev/guide/zoneless
