# Technology Pack `typescript/angular`

**Statut : implémenté** — version du pack 2.1.0. Angular ≥ 16, TypeScript ≥ 5.0 (voir `pack.yml`).

Ce pack raffine les contrôles universels du Core pour Angular et fournit les vérifications npm/pnpm/yarn exécutées par `engstd gate`. Chaque contrôle `NG-*` déclare le contrôle du Core qu'il raffine (`refines`).

| Élément | Fichier |
|---|---|
| Manifeste (versions, détection, outils, limites) | [`pack.yml`](pack.yml) |
| Contrôles `NG-*` | [`controls/controls.yml`](controls/controls.yml) |
| Vérifications automatisées | [`quality-gates/checks.yml`](quality-gates/checks.yml) |
| Checklist de sortie | [`checklists/frontend.md`](checklists/frontend.md) |
| Guide de revue | [`audits/review-guide.md`](audits/review-guide.md) |
| Guides de développement (TypeScript, Angular, sécurité, tests) | [`development/`](development/README.md) |

## Détection
Un composant est détecté dans tout dossier (profondeur ≤ 3, hors `node_modules/`, `dist/`…) contenant `angular.json`, ou un `package.json` qui déclare `@angular/core`. Le gestionnaire de paquets est déduit du lockfile : `pnpm-lock.yaml`, puis `yarn.lock`, sinon npm.

## Vérifications

| Check | Exécuté si | Sinon |
|---|---|---|
| `angular.lint` | script `lint` + `node_modules` | NOT_RUN |
| `angular.typecheck` | `tsconfig.json` + `node_modules/.bin/tsc` | NOT_APPLICABLE / NOT_RUN |
| `angular.test` | script `test` + `node_modules` | NOT_RUN |
| `angular.build` | script `build` + `node_modules` | NOT_RUN |
| `angular.npm-audit` | npm + `package-lock.json` | NOT_APPLICABLE / NOT_RUN |
| `angular.format` | configuration Prettier + binaire local | NOT_RUN |
| `angular.depcruise` | configuration dependency-cruiser + binaire local | NOT_RUN |

Le moteur n'installe jamais les dépendances : exécuter `npm ci` (ou l'équivalent) avant `engstd gate`, en local comme en CI.

## Guide d'implémentation (repris de la baseline 1.x)

Résumé par thème ; le détail, avec les différences entre versions et les sources, est dans les
[guides de développement](development/README.md).

### Architecture — `ARC-LAYER-001`, `CQ-DUP-001`
- Organiser par fonctionnalité métier lorsque c'est adapté, plutôt que par seul type technique.
- Les composants gèrent la présentation et l'interaction ; les services/facades coordonnent le comportement applicatif.
- Contrats d'API explicites ; ne pas dupliquer l'autorité métier du backend dans le navigateur.
- Chargement différé par route lorsque c'est utile ; propriété de l'état explicite.
- Éviter les composants ou services géants, les imports circulaires et l'état global mutable partagé — `ARC-DEP-001`.

### Sécurité
- Les guards améliorent l'expérience mais ne sont pas des contrôles d'autorisation — `NG-SEC-002`.
- Données d'API, paramètres d'URL, stockage local et saisies sont non fiables — `SEC-INPUT-001`.
- Éviter la manipulation directe du DOM, `innerHTML` et `bypassSecurityTrust*` sauf cas revu et délimité — `NG-SEC-001`.
- Compilation AOT pour la production (défaut des versions supportées) ; CSP et Trusted Types selon l'hébergement — `NG-SEC-005`.
- XSRF : l'aide côté client ne protège rien sans validation serveur — `NG-SEC-004`.
- Aucun secret durable dans le bundle ni les source maps ; pas de jeton dans les URL ; pas de données sensibles en console — `NG-SEC-003`.

### TypeScript — `NG-TS-001`
- `strict` activé ; envisager `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitReturns`, `noFallthroughCasesInSwitch`.
- `unknown` plutôt que `any` aux frontières non fiables ; valider à l'exécution.
- Unions discriminées pour les états et les résultats d'API ; les types de compilation ne sont pas une validation.

### Performance et accessibilité
- Budgets de bundle suivis et fonctionnalités lourdes en chargement différé — `NG-PERF-001`.
- Éviter les abonnements inutiles et les fuites mémoire ; OnPush/signals selon la version et les mesures — `PERF-MEASURE-001`.
- Paginer ou virtualiser les grands volumes.
- Clavier, libellés, focus, contraste et sémantique pour les parcours critiques — `NG-A11Y-001`.

## Limites
Voir la section `limitations` de [`pack.yml`](pack.yml).
