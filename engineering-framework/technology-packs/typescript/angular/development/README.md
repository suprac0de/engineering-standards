# Guides de développement — `typescript/angular`

Ces guides précisent, pour TypeScript et Angular, les guides du Core (`core/development/guides/`). Ils ne définissent
aucune exigence : les exigences sont les contrôles du catalogue qu'ils citent. Point d'entrée : la skill
`angular-baseline`, qui les charge à la demande ; les skills de développement du Core y renvoient pour la partie propre
à la technologie.

| Guide | À charger quand | Skills qui le chargent |
|---|---|---|
| [`typescript.md`](typescript.md) | types, options du compilateur, données reçues, états, nombres et montants | `angular-baseline`, `secure-coding-guardian` |
| [`angular.md`](angular.md) | composants, injection, signals, gabarits, HTTP, formulaires, détection des changements | `angular-baseline`, `api-designer` |
| [`angular-security.md`](angular-security.md) | rendu de contenu, URL, CSP, XSRF, jetons, dépendances, rendu serveur | `angular-baseline`, `secure-coding-guardian` |
| [`angular-testing.md`](angular-testing.md) | écrire ou modifier des tests | `angular-baseline`, `test-engineer` |

## Règles communes
- **Versions d'abord.** Chaque guide commence par une section « Versions ». Lire les versions réelles
  (`python3 engineering-framework/tools/engstd.py detect`, `stack.frontend` du profil, `package.json`) avant
  d'utiliser une API citée. Si une version est inconnue, le signaler comme hypothèse dans le compte rendu et suivre le
  code existant plutôt que supposer la version la plus récente.
- **Pas de montée de version implicite.** Angular se met à jour par `ng update`, une version majeure à la fois, dans
  une tâche dédiée (`MNT-DEPS-001`, `MNT-VERSION-001`). La version de TypeScript est imposée par celle d'Angular.
- **API non stables.** Une API marquée *experimental* ou *developer preview* peut changer même dans une version
  corrective : pas dans le code de production sans décision explicite.
- **Conventions du projet.** Standalone ou NgModules, signals ou RxJS, avec ou sans zone.js : ne pas introduire un
  second motif à côté d'un motif établi sans décision (`MNT-CONSIST-001`).
- **Sources.** Rédigés à partir de la documentation officielle, consultée le 2026-12-06 et citée en fin de guide.
  En cas d'écart, la documentation de la version utilisée par le projet fait foi.
