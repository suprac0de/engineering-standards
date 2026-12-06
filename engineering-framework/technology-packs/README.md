# Technology Packs

Un Technology Pack raffine les contrôles **universels** du Core pour une technologie précise et fournit les vérifications automatisées qui produisent la preuve. Le Core ne dépend d'aucun pack ; un pack peut dépendre d'un autre pack (`depends_on`), jamais l'inverse.

## Packs disponibles

| Pack | Statut | Composant | Préfixe | Contrôles | Checks |
|---|---|---|---|---|---|
| [`java/spring-boot`](java/spring-boot/README.md) | **implémenté** | backend | `SPRING` | 13 | Maven, Gradle, Checkstyle, SpotBugs, Spotless, Dependency-Check |
| [`typescript/angular`](typescript/angular/README.md) | **implémenté** | frontend | `NG` | 11 | lint, types, tests, build, npm audit, Prettier, dependency-cruiser |
| [`python/django`](python/django/README.md) | planifié | backend | `DJANGO` | — | — |
| [`dart/flutter`](dart/flutter/README.md) | planifié | mobile | `FLUTTER` | — | — |
| [`typescript/react`](typescript/react/README.md) | planifié | frontend | `REACT` | — | — |
| [`javascript/nodejs`](javascript/nodejs/README.md) | planifié | backend | `NODE` | — | — |

Un pack **planifié** ne fournit que la détection : le composant est signalé, mais seuls les contrôles du Core s'appliquent. Aucun rapport ne présente une couverture spécifique pour un pack planifié, et le validateur refuse qu'un tel pack déclare des contrôles ou des checks.

L'état exact se lit avec `python3 engineering-framework/tools/engstd.py validate`, qui compte les contrôles par source.

## Structure d'un pack

```
technology-packs/<langage>/<technologie>/
├── pack.yml                     # manifeste (obligatoire) — schéma core/schemas/pack.schema.json
├── README.md                    # statut, détection, vérifications, guide d'implémentation, limites
├── controls/controls.yml        # contrôles <PREFIXE>-* — schéma core/schemas/control.schema.json
├── quality-gates/checks.yml     # vérifications — schéma core/schemas/checks.schema.json
├── checklists/<composant>.md    # checklist de sortie (facultatif)
├── audits/review-guide.md       # où regarder lors d'une revue (facultatif)
└── development/                 # guides de développement chargés par la skill technologique (facultatif)
    ├── README.md                # carte des guides : à charger quand, skills qui les chargent
    └── <sujet>.md               # commence par « ## Versions », finit par « ## Sources »
```

L'identifiant du pack (`id`) doit être égal au chemin `<langage>/<technologie>`.

## Ajouter un pack — convention

1. **Créer le manifeste** `pack.yml` avec `status: planned` :
   - `control_prefix` unique (2 à 10 majuscules), différent des préfixes du Core et des autres packs ;
   - `technologies[].supported` : plages **réellement** visées (`">=3.0 <5.0"`) ;
   - `detection.markers` : fichiers marqueurs et contenus discriminants (`contains_any`, `not_contains`) ; éviter les marqueurs qui chevauchent un autre pack ;
   - `limitations` : au moins une ligne, honnête.
2. **Écrire les contrôles** dans `controls/controls.yml` :
   - chaque contrôle **raffine** un contrôle du Core (`refines: [SEC-XSS-001]`) ; un contrôle sans `refines` déclenche un avertissement, car il risque de dupliquer une exigence ;
   - ne pas réécrire une exigence du Core : ne décrire que ce qui est propre à la technologie ;
   - références vérifiables (`core/standards/references.yml`) ; aucune référence inventée ;
   - voir `docs/controls/adding-a-control.md` dans le dépôt `engineering-standards` (non installé dans les projets)
     pour le modèle complet.
3. **Écrire les checks** dans `quality-gates/checks.yml` :
   - `scope: component` (exécution dans chaque composant détecté) ;
   - `tool.executables` par ordre de préférence (wrapper local avant outil global) ;
   - `requires` pour les préconditions : si elles manquent, le résultat est `NOT_RUN`, jamais `PASS` ;
   - `run.args` en liste d'arguments, jamais de chaîne shell ; `timeout_seconds` obligatoire en pratique ;
   - `result.pass_exit_codes` / `fail_exit_codes` explicites (ou `fail_exit_code_min` pour un outil dont le code de sortie compte les violations) : tout autre code donne `ERROR` ;
   - lier chaque check à ses contrôles (`controls`) et, réciproquement, citer le check dans `verification.checks` du contrôle si le contrôle est `automated`.
4. **Documenter** : `README.md` (statut, détection, tableau des checks, limites), puis checklist et guide de revue.
   Les guides de développement (`development/`) peuvent précéder les contrôles, y compris pour un pack planifié :
   chaque guide commence par une section « Versions » (plages prises en charge, différences entre versions majeures,
   conduite à tenir si la version est inconnue) et finit par « Sources » (documentation officielle citée, date de
   consultation) ; il cite des contrôles existants sans définir d'exigence. Les déclarer dans `documents` de
   `pack.yml` et les relier à une skill.
5. **Valider** : `python3 engineering-framework/tools/engstd.py validate` doit afficher 0 erreur.
6. **Tester** : ajouter un projet de démonstration sous `tests/fixtures/` et des tests de détection et d'exécution (outils simulés).
7. **Passer à `status: implemented`** seulement quand contrôles, checks, documentation et tests existent, puis augmenter `version` et ajouter une entrée au `CHANGELOG.md`.

## Versionnement d'un pack
- `version` suit SemVer, indépendamment de la version du framework.
- Retirer un contrôle ou changer sa sévérité à la hausse est une modification **MAJEURE** du pack.
- Un contrôle retiré passe d'abord `status: deprecated` avec `replaced_by` ; son identifiant n'est jamais réutilisé.
