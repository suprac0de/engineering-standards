# Rapport de mise en œuvre de la V2

Rapport de clôture du chantier V2 (« Engineering Standards Platform », version visée `2.0.0`) sur la branche
`feature/v2-engineering-platform`. Il remplace la note de passation `v2-handoff.md`, dont il reprend les décisions ;
la note a été retirée à la clôture et reste lisible dans le commit « WIP V2 » (`0e93c9b`). Rédigé le 2026-12-05,
complété le 2026-12-16 avant la publication.

À la rédaction de ce rapport, rien n'était fusionné dans `main` et aucun tag n'était posé.

## 1. Ce que livre la V2

| Lot | Contenu |
|---|---|
| Core | catalogue de contrôles à identifiants stables (10 domaines, 148 contrôles avec ceux des packs et des profils), schémas JSON, modèle de risque, modèle de maturité, checks automatisés, politiques de gate `default`, `strict`, `internal`, sources normatives épinglées (`references.yml`) |
| Packs | `java/spring-boot` et `typescript/angular` implémentés ; `python/django`, `dart/flutter`, `typescript/react`, `javascript/nodejs` planifiés (détection seule) |
| Profils d'architecture | monolithe, monolithe modulaire, microservices, hybride, serverless ; fitness functions |
| Moteur `engstd` | `validate`, `detect`, `controls`, `gate`, `report`, `assess`, `fitness`, `profile check|migrate`, `exceptions`, `render`, `version` ; rapports Markdown, JSON, SARIF ; verdicts `GO`, `GO_WITH_CONDITIONS`, `NO_GO`, `INSUFFICIENT_EVIDENCE` |
| Procédures et modèles | `core/audits/` (règles communes et une procédure par audit), `core/templates/` (finding, rapport, ADR, exemples YAML validés) |
| Skills | 12 distribuées et `standards-maintenance` (interne), en français, avec repli sans moteur |
| Installateurs | `install.sh` et `install.ps1` : versions publiées, verrou, manifeste d'empreintes, détection des modifications locales, sauvegarde et restauration, packs, simulation, migration depuis la 1.x |
| Compatibilité 1.x | anciens chemins conservés en fichiers de redirection ; empreintes de toutes les versions 1.x des fichiers installés (`scripts/legacy-checksums.txt`) |
| CI | CI du dépôt (GitHub Actions sous Linux, macOS, Windows ; GitLab CI) ; modèles de CI pour les projets (`engineering-framework/integrations/ci/`) |
| Documentation | `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `docs/` (prise en main, migration, contrôles, packs, audits et maturité, CI/CD, développement et versions) |

## 2. Résultats des vérifications

Exécution finale le 2026-12-05 sur l'état final de la branche (contenu des commits de clôture, voir §8), poste
Windows 11 : Python 3.15.0, PyYAML 6.0.4 (avec libyaml), Git 2.56.0, Git Bash (bash 5.3.15), Windows PowerShell
5.1.26100.

| Vérification | Commande | Résultat |
|---|---|---|
| Catalogue, packs, profils, checks, politiques | `python engineering-framework/tools/engstd.py validate --strict` | 0 erreur, 0 avertissement ; 148 contrôles (Core 101, Spring Boot 13, Angular 11, profils 23), 28 checks |
| Empreintes 1.x | `python scripts/dev/generate_legacy_checksums.py --check` | à jour (code 0) |
| Syntaxe de `install.sh` | `bash -n scripts/install.sh` (Git Bash) | code 0 |
| Syntaxe de `install.ps1` | parseur PowerShell 5.1 (`Parser::ParseFile`) | 0 erreur |
| Tests, avec Git Bash | `ENGSTD_TEST_BASH="C:\Program Files\Git\bin\bash.exe" python -m unittest discover -s . -p "test_*.py" -v` (dans `tests/`) | **143 tests, 0 échec, 4 ignorés** (50 min) |
| Tests, sans bash désigné | même commande sans `ENGSTD_TEST_BASH` | 143 tests, 0 échec, 34 ignorés avec un motif `NOT_RUN` explicite (`install.sh` 23, scripts et parcours des modèles de CI 7, parité 2, `jsonschema` 1, liens symboliques 1) (3 min) |

Répartition des 143 tests : catalogue 20, modèles de CI 13, détection 9, documentation 2, fitness 12, gates 18,
`install.ps1` 8 (dont 2 tests de parité octet pour octet avec `install.sh`), `install.sh` 23, intégration Claude
Code 5, profil, risque et sélection 15, rapports 15, versions 3.

Les artefacts Gradle et la note de passation ont été retirés après ces exécutions (§4). `validate --strict`, les
empreintes 1.x et la suite sans bash désigné ont ensuite été relancés, avec les mêmes résultats. La suite avec Git Bash
n'a pas été relancée : les tests des installateurs ne copient que `engineering-framework/`, `.claude/skills/`,
`scripts/legacy-checksums.txt` et `VERSION`, et aucun de ces fichiers n'a changé.

Pour mémoire, la dernière exécution complète de la première session (Linux, Python 3.14, bash, sans PowerShell)
donnait 127 tests, 2 échecs attendus (documentation alors manquante) et 8 ignorés (tous les tests de `install.ps1`).

### Complément du 2026-12-16 : Linux et PowerShell 7

La CI de GitHub n'ayant pas pu démarrer (§3), ses étapes ont été exécutées sous Linux dans des conteneurs Docker, sur la
branche corrigée (§5) :

| Environnement | Résultat |
|---|---|
| Python 3.13 | 144 tests, 0 échec, 9 ignorés (PowerShell 8, `jsonschema` 1) |
| Python 3.9 | 144 tests, 0 échec, 9 ignorés (mêmes motifs) |
| Python 3.11 et PowerShell 7.5 | 144 tests, 0 échec, 1 ignoré (`jsonschema`) |

`validate --strict`, les empreintes 1.x, `bash -n` et `shellcheck` y passent aussi. Sous Windows, seuls les tests
concernés par ces corrections ont été relancés, sans échec.

## 3. Vérifications `NOT_RUN`

Rien de ce qui suit n'est réputé réussi :

- **Liens symboliques sous Windows** (3 tests : `install.sh` ×2, `install.ps1` ×1) : création de liens impossible sur le
  poste (mode développeur inactif). Ces tests passent sous Linux.
- **Validation croisée avec `jsonschema`** (1 test) : dépendance de test facultative non installée ; le validateur
  intégré, lui, est testé.
- **PowerShell 7 sous Windows et macOS** : exécuté seulement sous Linux ; sous Windows, `install.ps1` a été exécuté par
  Windows PowerShell 5.1.
- **macOS et bash 3.2** : jamais exécutés. `install.sh` est écrit pour bash 3.2, sans vérification réelle.
- **CI** : les workflows du dépôt (`.github/workflows/ci.yml`, `.gitlab-ci.yml`) et les modèles pour les projets
  n'ont jamais tourné sur GitHub ni sur GitLab. Sur la demande de fusion, GitHub a refusé de démarrer les tâches
  (« account is locked due to a billing issue »). Les tests exécutent localement les scripts des modèles, sauf l'étape
  `pip install --require-hashes` (réseau).
- **Outils réels des checks** (Maven, Gradle, npm, gitleaks, semgrep, trivy, sonar-scanner, ZAP) : les checks sont
  testés avec un outil simulé (`tests/support/fake_tool.py`), jamais avec les vrais outils.

## 4. Décisions

### Décisions d'architecture D1 à D8
Détaillées dans [`target-architecture.md`](../architecture/target-architecture.md#8-décisions-darchitecture) :

- **D1** — la racine distribuée reste `engineering-framework/` ;
- **D2** — moteur en Python 3.9 ou plus récent avec PyYAML pour seule dépendance ; installateurs sans Python ;
- **D3** — aucun chemin 1.x n'est supprimé en 2.x (fichiers de redirection) ;
- **D4** — versions publiées par tags et verrou par projet (`project/framework.lock`) ;
- **D5** — les modifications locales sont détectées, jamais écrasées silencieusement ;
- **D6** — vocabulaire unique de verdicts et de statuts ;
- **D7** — les skills restent dans `.claude/skills/` du dépôt source ; liste distribuée dans `integration.yml` ;
- **D8** — le suivi du dossier `project/` par git est un choix explicite (`--track-project-config`).

### Autres décisions
- **D9** — skills réécrites en français ; leurs descriptions portent des mots-clés français et anglais pour le
  déclenchement.
- **Périmètre par type d'audit** : `security-audit` couvre les domaines security et devsecops ;
  `architecture-review` le domaine architecture et les contrôles des profils ; `performance-audit` et `testing-audit`
  leur domaine ; `code-review` et `ai-code-challenge` sont limités aux contrôles pour lesquels une preuve est fournie ;
  les autres audits couvrent tout ce qui est applicable. `--control` est prioritaire sur `--domain` ; une preuve
  fournie hors périmètre est toujours réintégrée.
- **Profil 1.x** : un `architecture.style` 1.x `layered` ou `hexagonal` est reporté dans `internal_structure`, et
  `style` reste `REPLACE_ME` au lieu d'être supposé `monolith` (aucun contrôle de profil n'est sélectionné tant que
  la topologie n'est pas renseignée). `target-architecture.md` a été aligné sur ce comportement.
- **Installateurs** :
  - `install.sh` impose `LC_ALL=C` (tri et classes de caractères identiques à `install.ps1`) ;
  - `install.ps1` est en ASCII avec BOM (PowerShell 5.1) ; ses textes accentués passent par des séquences `\uXXXX`
    (fonction `T`) ; les blocs `CLAUDE.md` et `.gitignore` sont traités en Latin-1 pour préserver les octets ;
  - sous Git Bash, `grep -U` et `awk -v BINMODE=3` préservent les retours chariot, comme sous Linux et dans
    `install.ps1` (voir §5) ; `.gitattributes` impose LF pour `*.sh` ;
  - `ENGSTD_INSTALL_REPO_URL` (miroir, `https://` ou `file://` seulement) est une option prise en charge, utilisée par
    les modèles de CI ; `ENGSTD_INSTALL_FAIL_AFTER` (injection de panne) est réservée aux tests ;
  - `ENGSTD_TEST_BASH` et `ENGSTD_TEST_POWERSHELL` choisissent les interpréteurs des tests.
- **Modèles de CI des projets** : le job lit `framework.lock`, refuse une référence non publiée (`ref: local`,
  branche), clone le framework au tag, vérifie que le tag pointe toujours vers le commit verrouillé, réinstalle avec
  `--expected-commit`, installe PyYAML avec empreintes, puis lance `engstd gate`. `INSUFFICIENT_EVIDENCE` ne bloque
  pas si `ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE=true` (phase d'adoption). Le modèle GitHub demande `actions: read`,
  exigé par l'envoi SARIF dans un dépôt privé.
- **Actions GitHub** épinglées par SHA de commit (vérifiés le 2026-12-04 par `git ls-remote`) : checkout v7.0.1,
  setup-python v7.1.0, upload-artifact v7.0.2, codeql-action/upload-sarif v4.39.5 ; même SHA dans la CI du dépôt et
  dans le modèle (vérifié par les tests). Image GitLab épinglée par empreinte (`python:3.13-trixie`).
- **PyYAML** épinglé pour la CI avec ses empreintes : 6.0.3 sous Python 3.9, 6.0.4 à partir de 3.10. Python 3.9 reste
  pris en charge (Python par défaut de RHEL 9).
- **Tests de migration 1.x** : l'installation 1.x de référence est reconstruite depuis le dernier commit 1.x publié
  sur `main` (`5d7ef8a`, constante `LAST_1X_COMMIT` de `tests/installer_support.py`).
- **Retraits à la clôture**, validés par les mainteneurs le 2026-12-05. Ces fichiers n'ont jamais fait partie d'une
  version publiée et ne sont pas installés dans les projets : ces retraits n'ont donc pas d'entrée dans `CHANGELOG.md`.
  - Artefacts de build commités par erreur dans `0e93c9b` : `tests/fixtures/multi-config/.gradle/` (10 fichiers,
    Gradle 9.8.1) et `tests/fixtures/multi-config/build/reports/problems/problems-report.html`. Ils provenaient d'une
    exécution de Gradle sur la démo et ne faisaient pas partie du cas de test (`pom.xml` et `build.gradle` dans le
    même dossier). Le `.gitignore` exclut désormais `tests/fixtures/*/.gradle/` et `tests/fixtures/*/build/`.
  - La note de passation `docs/assessment/v2-handoff.md`, remplacée par ce rapport, comme elle le prévoyait.

## 5. Anomalies trouvées et corrigées pendant la clôture

- **Git Bash (Windows) et retours chariot** : `grep`, `sed` et `awk` de Git Bash retirent les CR en mode texte. Trois
  conséquences, reproduites par les tests avant correction :
  - `grep -l "$CR"` ne trouvait jamais de fichier CRLF : avec une source extraite en CRLF (`core.autocrlf=true`),
    l'installation échouait sur « empreinte inattendue après copie » puis restaurait l'état initial ;
  - le remplacement du bloc `CLAUDE.md` retirait les CR des lignes existantes du projet (réinstallation non
    idempotente) ;
  - le renseignement des valeurs du profil retirait les CR : arborescences différentes entre `install.sh` et
    `install.ps1` (test de parité).
  Corrections : `grep -lU`, `awk -v BINMODE=3`, renseignement du profil par `awk` (valeur passée par l'environnement),
  sans effet sous Linux et macOS.
- **Tests sous Windows** : `shutil.rmtree` échouait sur les objets git en lecture seule ; fonction `remove_tree`
  dans `tests/installer_support.py`.
- **Documentation** : `implementation-plan.md` citait une option `--write` inexistante (remplacée par
  `profile migrate --output`, qui écrit un nouveau fichier sans modifier l'original) ; `current-state.md` complété par
  le défaut 1.x de détection de Checkstyle (`checkstyle-maven-plugin` au lieu de `maven-checkstyle-plugin`, I12) ;
  `target-architecture.md` §5 aligné sur le code (style 1.x et absence de champ `architecture.contexts`).

Corrigé le 2026-12-16, avant la publication :

- **Options du moteur** : `--project`, `--framework` et `--lang` étaient ignorées quand elles précédaient la commande.
- **Tests des modèles de CI sous Linux** : adresse `file://` incorrecte hors de Windows, trois tests en échec.
- **`shellcheck`** : huit remarques mineures sur `install.sh` faisaient échouer l'étape de CI ; comportement inchangé.

## 6. PowerShell : historique

Pendant la première session (Linux), `install.ps1` n'avait jamais été exécuté : le binaire `pwsh` téléchargé
(sommes de contrôle vérifiées) avait été bloqué par le classifieur de sécurité de Claude Code, et ce blocage n'a pas
été contourné. Pendant la clôture, sur un poste Windows 11, `install.ps1` a été exécuté par ses tests sous Windows
PowerShell 5.1, y compris le test de parité octet pour octet avec `install.sh` (Git Bash). Le 2026-12-16, les mêmes
tests ont été exécutés avec PowerShell 7.5 sous Linux, dans un conteneur.

## 7. Points ouverts, à décider par les mainteneurs

1. **Contact du code de conduite** : reporté par les mainteneurs le 2026-12-16 ; la 2.0.0 est publiée sans lui et
   `CODE_OF_CONDUCT.md` l'indique.
2. **Signalement privé des vulnérabilités** : activé sur GitHub (vérifié le 2026-12-16).
3. **Ordre de publication** : fusionner dans `main`, puis poser aussitôt le tag `v2.0.0`. Entre les deux, un projet
   qui lance l'installateur depuis `main` installe la branche `main` avec un avertissement « non reproductible »
   (D4), et une installation 1.x existante s'arrête tant que `--allow-major` n'est pas donné.
4. **CI jamais exécutée** : les workflows GitHub Actions et GitLab CI n'ont jamais tourné (§3).
   Points à confirmer au premier passage :
   - disponibilité de Python 3.9 pour `setup-python` sur `ubuntu-24.04` (version en fin de vie depuis octobre 2025) ;
   - prise en compte par Dependabot de `engineering-framework/tools/requirements-ci.txt` (nom de fichier et empreintes) ;
   - comportement des tests de `install.sh` sous macOS (`/bin/bash` 3.2) et de PowerShell 7 sous Windows et macOS.

## 8. Découpage des commits

Le commit « WIP V2 » (`0e93c9b`) était déjà poussé sur `origin/feature/v2-engineering-platform` : il n'a pas été
scindé. Le 2026-12-16, l'historique de la branche a été réécrit, à la demande du mainteneur, pour retirer une mention de
co-auteur des messages : identifiants changés, contenu identique aux identifiants cités près. Le travail de clôture forme neuf commits successifs
au-dessus de lui (découpage validé par les mainteneurs le 2026-12-05) :

| # | Commit | Fichiers |
|---|---|---|
| 1 | Installateurs : retours chariot préservés sous Git Bash, miroir documenté, tests sous Windows | `scripts/install.sh`, `scripts/install.ps1`, `.gitattributes`, `tests/installer_support.py`, `tests/test_installer_sh.py` |
| 2 | Modèles de CI pour les projets : GitHub Actions et GitLab CI | `engineering-framework/integrations/ci/` (`github-actions.yml`, `gitlab-ci.yml`, `README.md`), `tests/test_ci_templates.py` |
| 3 | CI du dépôt : GitHub Actions (Linux, macOS, Windows), GitLab CI, Dependabot | `.github/workflows/ci.yml`, `.github/dependabot.yml`, `.gitlab-ci.yml` |
| 4 | Versions : journal des modifications, politique de versionnage, guide de migration 1.x vers 2.0 | `CHANGELOG.md`, `docs/development/versioning.md`, `docs/getting-started/migration-1.x-to-2.0.md`, `tests/test_versioning.py` |
| 5 | Documentation V2 : README, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT et docs/ | `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, le reste de `docs/` (prise en main, contrôles, packs, audits, CI/CD, développement) |
| 6 | Core : politiques, checklist, pipeline, commandes et registre traduits en français | `engineering-framework/core/{policies,checklists,quality-gates,standards}/*.md` |
| 7 | CLAUDE.md racine réécrit pour la V2 ; corrections documentaires | `CLAUDE.md`, `docs/architecture/target-architecture.md`, `docs/assessment/current-state.md`, `docs/assessment/implementation-plan.md`, `.claude/skills/standards-maintenance/SKILL.md` |
| 8 | Démos de test : retrait d'artefacts Gradle commités par erreur | `.gitignore`, `tests/fixtures/multi-config/.gradle/`, `tests/fixtures/multi-config/build/` |
| 9 | Rapport de clôture de la V2 ; retrait de la note de passation | `docs/assessment/v2-implementation-report.md`, `docs/assessment/v2-handoff.md` (retrait) |

La suite complète, avec les tests des installateurs, n'a été exécutée que sur l'état final (§2). Les commits 1 à 8
ont été vérifiés un par un dans un worktree temporaire, avec tous les tests sauf ceux des installateurs :

- les commits 1 à 4 échouent sur les deux mêmes tests que `0e93c9b` : `test_docs` (liens vers la documentation
  ajoutée au commit 5) et `test_integration_claude` (tableau des skills du `README.md`, réécrit au commit 5) ;
- les commits 5 à 8 passent.

L'historique de la branche n'est donc pas vert à chaque commit. Si `main` doit l'être, fusionner par écrasement
(« squash ») en un seul commit `2.0.0`.
