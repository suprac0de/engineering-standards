# CLAUDE.md

Ce fichier guide Claude Code (claude.ai/code) lorsqu'il modifie le dépôt `engineering-standards` lui-même. Pour
utiliser le framework dans un projet, c'est `engineering-framework/CLAUDE.md` qui s'applique.

## Ce qu'est ce dépôt
**Engineering Standards Platform** (version dans `VERSION`) : un framework de gouvernance distribué sous forme de
fichiers, accompagné d'un moteur de contrôle en Python (`engstd`), de deux installateurs et de skills Claude Code. Il
n'y a pas d'application à construire, mais il y a du code (moteur, installateurs) et des tests.

Le contenu est en français : documentation, skills, politiques, messages du moteur et des installateurs. Les
identifiants techniques restent en anglais (clés YAML, statuts, verdicts, commandes, identifiants de contrôles). Toute
nouvelle rédaction se fait en français. `README.md` est la documentation utilisateur ; `CONTRIBUTING.md` les règles de
contribution ; `docs/` la documentation détaillée.

## Ce qui est installé dans un projet
`scripts/install.sh` et `scripts/install.ps1` installent, depuis un tag publié du dépôt GitHub
(`suprac0de/engineering-standards`) ou un miroir (`ENGSTD_INSTALL_REPO_URL`) :
- les skills, agents et rules déclarés dans `engineering-framework/integrations/claude-code/integration.yml`, sous
  `.claude/skills/`, `.claude/agents/engineering-framework/` et `.claude/rules/engineering-framework/` ;
- le contenu de `engineering-framework/`, `project/` excepté : le profil est créé s'il manque, jamais écrasé ;
- `engineering-framework/project/framework.lock` (version, commit, packs) et `engineering-framework/.install-manifest`
  (empreintes) ;
- un bloc balisé dans le `CLAUDE.md` du projet (contenu : `integrations/claude-code/claude-md-block.md`, qui importe
  `engineering-framework/CLAUDE.md`) et dans son `.gitignore` ; le reste de ces fichiers n'est jamais modifié.
  Aucun fichier de réglages de Claude Code n'est modifié : hooks et permissions proposés passent par
  `engstd claude-settings` (`integrations/claude-code/settings.fragment.json`).

Ne sont pas installés : `README.md`, `docs/`, `examples/`, `tests/`, `scripts/`, `.github/`, `.gitlab-ci.yml` et la skill interne
`standards-maintenance` (liste `internal_skills` d'`integration.yml`). Par défaut, les installateurs installent ce
qui est **publié** (tag poussé), pas l'arbre de travail local ; `--source <dossier>` installe depuis une copie locale
(tests, hors ligne) et `--ref` une référence non publiée.

## Deux fichiers CLAUDE.md
- Ce fichier : modifier le framework.
- `engineering-framework/CLAUDE.md` : règles livrées aux projets (mission, vérification, compte rendu, autorité). Le
  modifier change le comportement de tous les projets qui installent la version suivante.

Convention de chemins : les fichiers de `engineering-framework/` se citent relativement à ce dossier (`core/...`) ;
les skills citent depuis la racine du projet cible (`engineering-framework/core/...`).

## Architecture
- `engineering-framework/core/controls/` — **catalogue de contrôles**, source unique des exigences : 10 domaines
  (préfixes `SEC`, `CQ`, `ARC`, `PERF`, `TST`, `REL`, `OBS`, `DOC`, `DSO`, `MNT`), applicabilité (`level`,
  `components`, `architectures`, `min_risk_tier`, `features_any`, `conditions`), vérification, références.
  `catalog.yml` déclare domaines, préfixes et fonctionnalités.
- `engineering-framework/core/` — aussi `policies/`, `checklists/`, `audits/` (procédures), `templates/`,
  `quality-gates/` (checks et politiques `default`, `strict`, `internal`), `risk/`, `maturity/`, `standards/`
  (sources normatives épinglées, `references.yml`), `schemas/` (schémas JSON de tous les fichiers YAML).
- `engineering-framework/core/development/` — couche développement : `routing.yml` (type, taille et signaux d'une
  tâche → workflow, skills, audits, contrôles ; signaux alignés sur `core/audits/change-risk-matrix.md`, vérifié par
  `tests/test_routing.py`), `workflows/`, `guides/`, `principles/`. Architecture :
  `docs/architecture/development-framework.md`.
- `engineering-framework/technology-packs/` — `java/spring-boot` (`SPRING-*`) et `typescript/angular` (`NG-*`)
  implémentés ; `python/django`, `dart/flutter`, `typescript/react`, `javascript/nodejs` **planifiés** : détectés
  seulement, sans contrôle ni check.
- `engineering-framework/architecture-profiles/` — `monolith` (`MONO`), `modular-monolith` (`MODMONO`),
  `microservices` (`MSVC`), `hybrid` (`HYB`), `serverless` (`SLS`) ; `fitness/` pour les fitness functions.
- `engineering-framework/tools/engstd.py` et `tools/lib/engstd/` — moteur : `validate`, `detect`, `controls`, `gate`,
  `report`, `assess`, `fitness`, `profile check|migrate`, `exceptions`, `render`, `route`, `claude-settings`, `version`.
  Python 3.9 ou plus récent
  et PyYAML (`tools/requirements.txt` ; `requirements-ci.txt` avec empreintes).
- `engineering-framework/integrations/` — `claude-code/` (listes des skills, agents et rules, bloc `CLAUDE.md`, hooks
  `hooks/`, réglages proposés `settings.fragment.json`) et `ci/` (modèles GitHub Actions et GitLab CI pour les
  projets).
- `engineering-framework/project/project-profile.yml` — copie exacte de `core/templates/project-profile.yml`
  (vérifié par `tests/test_catalog.py`) : modifier les deux ensemble.
- `engineering-framework/{policies,checklists,standards,templates,architecture,quality-gates,backend-spring,frontend-angular,audits}/`
  — fichiers de redirection 1.x vers les nouveaux emplacements. Ne jamais les supprimer en 2.x.
- `.claude/skills/` — 22 skills distribuées et `standards-maintenance` (interne) ; `.claude/agents/engineering-framework/`
  (2 agents) et `.claude/rules/engineering-framework/` (6 rules) distribués. Ils sont actifs aussi dans ce dépôt.
- `scripts/` — installateurs, `legacy-checksums.txt` (empreintes de toutes les versions 1.x des fichiers installés,
  pour reconnaître un fichier personnalisé), `dev/generate_legacy_checksums.py`, `dev/run_scenarios.py` (scénarios
  en session réelle avec `claude -p` : rien n'est exécuté sans `--execute`, qui consomme du quota ou du crédit ;
  demander avant de l'utiliser), `dev/measure_skill_triggering.py` (déclenchement automatique des skills, corpus
  `tests/triggering/cases.yml`, même règle : rien sans `--execute`, demander avant) et `dev/framework_indicators.py`
  (indicateurs du dispositif).
- `examples/` — boutique de démonstration `demo-shop/` (Spring Boot 4.2, Angular 22, profil rempli de valeurs
  fictives) et tutoriels `tutorials/` (00 à 06). Ses défauts sont **volontaires** : listés dans
  `tutorials/solutions.md`, jamais signalés dans le code (vérifié par `tests/test_examples.py`) ; ne pas les
  corriger. Changer une version, un défaut ou une sortie du moteur citée oblige à mettre à jour tutoriels et
  solutions ; `ENGSTD_TEST_EXAMPLES_BUILD=1` exécute en plus les tests et le build de la boutique (plusieurs minutes,
  Java 17 et Node.js requis).
- `tests/` — `unittest`, fixtures sous `tests/fixtures/` (projets de démonstration), scénarios de développement sous
  `tests/scenarios/` (A à F de la mission, G à T d'intégration, dont O à S pour les tutoriels d'`examples/` et T pour
  une fonctionnalité standard menée jusqu'au code ; format dans leur `README.md`) ; demandes en langage naturel
  sous `tests/triggering/` (une skill distribuée nouvelle exige une demande qui la vise).

## Principes à préserver
- Un contrôle non exécuté est `NOT_RUN`, jamais `PASS` ; aucun chemin de code ne produit `PASS` sans preuve.
- Une information inconnue (`REPLACE_ME` = « non défini ») est traitée de façon prudente : contrôle retenu, hypothèse
  signalée.
- L'implémenteur ne s'auto-approuve jamais ; les skills de revue ne modifient pas le code, seule
  `remediate-findings` corrige, sur un finding explicitement sélectionné.
- Les versions et le profil réels du projet priment sur les exemples génériques.
- Aucune certification revendiquée ; aucune fonctionnalité planifiée présentée comme disponible.
- Une exigence est définie une seule fois, dans le catalogue ; politiques, checklists et skills citent des
  identifiants. Un identifiant publié n'est jamais réutilisé ni renommé (`deprecated` + `replaced_by`).
- Aucune référence normative (ASVS, CWE, OWASP…) sans vérification dans la source épinglée.
- `reporting_language` du profil : français s'il n'est pas renseigné ; chaque skill le respecte.

## Vérifier un changement
```bash
python3 engineering-framework/tools/engstd.py validate --strict
python3 scripts/dev/generate_legacy_checksums.py --check     # historique git complet nécessaire
bash -n scripts/install.sh
cd tests && python3 -m unittest discover -s . -p "test_*.py"
```
- Sous Windows : `python` au lieu de `python3`, et `ENGSTD_TEST_BASH="C:\Program Files\Git\bin\bash.exe"` pour que
  les tests de `install.sh` s'exécutent (sinon ils sont ignorés : `NOT_RUN`) ; `ENGSTD_TEST_POWERSHELL` choisit
  `pwsh` ou `powershell` (5.1). Sous Git Bash, les tests des installateurs prennent plusieurs minutes.
- Les tests des installateurs copient `engineering-framework/` et `.claude/{skills,agents,rules}/` au début de chaque
  test et exécutent `scripts/` directement : ne pas modifier ces dossiers pendant qu'ils s'exécutent.
- Tout se fait dans des dossiers temporaires : ne jamais exécuter un installateur ni le moteur en écriture sur un
  projet réel pour tester.
- Un test ignoré faute d'outil (bash, PowerShell, liens symboliques, `jsonschema`) est `NOT_RUN` dans le compte rendu.
- Les faux secrets de `tests/test_fitness_cli.py` (test du masquage), de `tests/test_hooks.py` (détection des
  hooks, construits par concaténation) et du scénario `tests/scenarios/J-hook-secret.yml` (clé d'exemple de la
  documentation AWS) sont volontaires.

## Installateurs
`install.sh` et `install.ps1` sont deux implémentations du **même** comportement : toute modification se fait dans
les deux, et le test de parité exige des arborescences installées identiques octet pour octet.
- `install.sh` : compatible bash 3.2 (macOS), `LC_ALL=C`, fins de ligne LF imposées par `.gitattributes`. Sous Git
  Bash, `grep`, `sed` et `awk` retirent les CR en mode texte : utiliser `grep -U` et `awk -v BINMODE=3` (sans effet
  ailleurs) pour préserver les octets ; pas de `sed -b` (absent sous macOS).
- `install.ps1` : ASCII avec BOM (PowerShell 5.1) ; textes accentués en `\uXXXX` via la fonction `T`.
- Codes de sortie 0 à 6, options (`--version`, `--ref`, `--update`, `--allow-major`, `--expected-commit`,
  `--packs`, `--track-project-config`, `--dry-run`, `--on-modified`…) et comportement documentés dans `README.md` ;
  les garder synchronisés.
- Les blocs `CLAUDE.md` et `.gitignore` du projet cible sont délimités par `engineering-framework:start/end` ; seul
  leur contenu est remplacé.

## Versions
`VERSION`, `ENGINE_VERSION` (`tools/lib/engstd/__init__.py`), `INSTALLER_VERSION` (`install.sh`) et
`$InstallerVersion` (`install.ps1`) sont égaux, et `CHANGELOG.md` a une section pour cette version
(`tests/test_versioning.py`). Règles : `docs/development/versioning.md`. Un tag publié n'est jamais déplacé.

## Ajouter, renommer ou retirer une skill, un agent ou une rule
Agent ou rule : le fichier, sa liste dans `integration.yml` (et `routing.yml` pour un agent proposé par le routage),
le bloc `CLAUDE.md` pour un agent (vérifié par `tests/test_claude_components.py`). Skill : mettre à jour ensemble le
dossier `.claude/skills/<nom>/` (frontmatter `name`, `description` et, au besoin, `argument-hint`),
`engineering-framework/integrations/claude-code/integration.yml`, `claude-md-block.md`,
`engineering-framework/CLAUDE.md` et le tableau du `README.md` (vérifié par `tests/test_integration_claude.py`). Les
installateurs lisent la liste dans `integration.yml` : rien n'y est codé en dur.

## Ajouter un contrôle, un check, un pack ou un profil
Utiliser la skill interne `/standards-maintenance` et `docs/controls/adding-a-control.md`, puis
`engstd validate --strict`.

## CI du dépôt
`.github/workflows/ci.yml` (Linux, macOS, Windows) et `.gitlab-ci.yml`. Actions épinglées par SHA de commit, avec la
version en commentaire ; le même SHA dans `ci.yml` et dans `engineering-framework/integrations/ci/github-actions.yml`
(`tests/test_ci_templates.py`).

## Règles de travail
- Demander validation avant toute opération destructive, tout changement incompatible ou décision irréversible ; ne
  supprimer aucun composant sans justification documentée (`CHANGELOG.md`).
- Ne commiter que sur demande ; ne rien fusionner, étiqueter ni pousser sur `main` sans accord explicite.
