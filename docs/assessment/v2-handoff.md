# V2 — état d'avancement et reprise du travail

Note de passation rédigée le 2026-12-04 à la mise en pause de la session. Elle permet de reprendre le chantier V2
sur un autre poste, avec ou sans l'historique de la conversation d'origine. À supprimer (ou à fondre dans
`docs/assessment/v2-implementation-report.md`) une fois la V2 terminée.

- Branche : `feature/v2-engineering-platform`, commit « WIP V2 » au moment de la pause. Rien n'est fusionné dans
  `main` : les installateurs distribués clonent toujours `main`, donc les projets existants ne voient encore rien.
- Version visée : `2.0.0` (fichier `VERSION` à la racine). Aucun tag n'est posé.

## 1. Reprendre sur un autre poste

```bash
git clone https://github.com/suprac0de/engineering-standards.git
cd engineering-standards
git checkout feature/v2-engineering-platform
# Prérequis des tests : Python >= 3.9 et PyYAML, bash, git avec l'historique complet (pas de clone superficiel).
python3 -m pip install --user -r engineering-framework/tools/requirements.txt
cd tests && python3 -m unittest discover -s . -p "test_*.py"
```

Autres vérifications utiles :

```bash
bash -n scripts/install.sh
python3 engineering-framework/tools/engstd.py validate --strict
python3 scripts/dev/generate_legacy_checksums.py --check     # historique git complet requis
```

Pour reprendre avec Claude Code : lui demander de lire ce fichier, puis `docs/architecture/target-architecture.md`
(décisions D1 à D8), `docs/assessment/current-state.md` et `docs/assessment/implementation-plan.md`, et de
poursuivre au point 4 ci-dessous.

## 2. État des tests à la pause

Dernière exécution complète, sur Linux avec Python 3.14 et bash : **127 tests, 2 échecs attendus, 8 ignorés**.

- Échecs attendus, qui disparaîtront avec la documentation restante :
  - `test_docs` : liens vers `docs/controls/README.md`, `docs/development/versioning.md` et
    `docs/getting-started/migration-1.x-to-2.0.md`, pas encore écrits ;
  - `test_integration_claude` : le `README.md` ne liste pas encore les nouvelles skills.
- 8 tests ignorés : tous ceux de `tests/test_installer_ps1.py`, faute de PowerShell sur le poste. Ils sont
  **NOT_RUN, pas réussis**.
- `scripts/install.ps1` n'a **jamais été exécuté**. Le binaire `pwsh` téléchargé (sommes de contrôle vérifiées) a été
  bloqué par le classifieur de sécurité de Claude Code ; ce blocage n'a pas été contourné. Seules ont été faites une
  relecture complète et une vérification structurelle (chaînes, blocs, parenthèses équilibrés). **Premier point à
  traiter sur un poste équipé de PowerShell** : lancer `tests/test_installer_ps1.py`, qui inclut un test de parité
  octet pour octet avec `install.sh`.
- Non vérifiés : macOS, Windows, Git Bash sous Windows, PowerShell 5.1 et 7. Les outils réels (mvn, gradle, npm,
  gitleaks, semgrep, trivy, sonar-scanner, shellcheck) sont absents du poste : les checks qui les appellent n'ont été
  testés que par simulation.

## 3. Ce qui est fait

| Lot | Contenu | État |
|---|---|---|
| Diagnostic | `docs/assessment/current-state.md`, `implementation-plan.md`, `docs/architecture/target-architecture.md` (D1–D8) | fait |
| Core | catalogue de contrôles (`core/controls/`), schémas, risque, maturité, quality gates (checks, politiques default/strict/internal), sources normatives épinglées | fait |
| Packs | java/spring-boot et typescript/angular implémentés ; django, flutter, react, nodejs déclarés « planned » | fait |
| Profils d'architecture | monolithe, monolithe modulaire, microservices, hybride, serverless ; fitness functions | fait |
| Moteur `engstd` | detect, controls --explain, gate, report --kind, assess, fitness, profile check/migrate, exceptions, validate, render ; rapports MD/JSON/SARIF ; verdicts ; exceptions datées ; approbations ; périmètre par type d'audit | fait, testé |
| Modèles et procédures | `core/templates/` (finding, rapport, ADR, exemples YAML validés) ; `core/audits/` (règles communes et une procédure par audit) | fait |
| Skills | 12 distribuées + `standards-maintenance` (interne) réécrites en français ; repli sans moteur | fait |
| Intégration Claude Code | `integrations/claude-code/` (liste des skills, bloc CLAUDE.md) ; `engineering-framework/CLAUDE.md` V2 | fait |
| Compatibilité 1.x | anciens chemins conservés en fichiers de redirection ; `scripts/legacy-checksums.txt` (empreintes 1.x) et son générateur | fait |
| `install.sh` | V2 complète : options, verrou, manifeste, sauvegarde, restauration, politique de version, packs, blocs | fait, 23 tests |
| `install.ps1` | V2 parallèle, ASCII avec BOM, compatible PowerShell 5.1 | écrit, **jamais exécuté** |
| Tests | catalogue, moteur, rapports, détection (démos dans `tests/fixtures/`), docs, intégration Claude, installateurs | fait |
| CI | `engineering-framework/tools/requirements-ci.txt` (PyYAML 6.0.3 / 6.0.4 avec empreintes PyPI) ; `engineering-framework/integrations/ci/github-actions.yml` (modèle pour les projets) | en cours |

## 4. Ce qui reste, dans l'ordre

1. **Modèles de CI pour les projets** (`engineering-framework/integrations/ci/`) :
   - relire `github-actions.yml` (brouillon terminé) ;
   - écrire `gitlab-ci.yml` (même logique : lecture du verrou, clone au tag, vérification du commit,
     `install.sh --expected-commit`, PyYAML avec empreintes, `engstd gate --out engstd-reports`, artefacts) ;
   - écrire `README.md` : prérequis `--track-project-config`, variable `ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE`,
     secrets uniquement par variables protégées, SARIF absent de GitLab gratuit ;
   - ajouter `tests/test_ci_templates.py` : YAML valide, actions épinglées par SHA, `permissions: contents: read`,
     `persist-credentials: false`, aucune expression `${{ }}` dans un `run:`, et exécution réelle du script de
     lecture du verrou sur un verrou valide, un verrou `ref: local` et un verrou absent.
   - Le commentaire d'`install.sh` présente `ENGSTD_INSTALL_REPO_URL` comme réservé aux tests et aux miroirs
     internes : le documenter comme option de miroir prise en charge (le modèle GitHub l'utilise).
2. **CI du dépôt** :
   - `.github/workflows/ci.yml` :
     - matrice ubuntu-24.04, macos-15 et windows-2025, avec Python 3.13, plus Python 3.9 sur Linux (la version minimale annoncée) ;
     - `fetch-depth: 0` et `persist-credentials: false` ;
     - `pip install --require-hashes -r engineering-framework/tools/requirements-ci.txt` ;
     - lancer `unittest`, `generate_legacy_checksums.py --check`, `engstd validate --strict` et shellcheck sur `install.sh` ;
     - vérifier la syntaxe de `install.ps1` avec le parseur PowerShell ;
     - sous Windows : `ENGSTD_TEST_BASH` pointant vers Git Bash, et une seconde passe de `test_installer_ps1` avec `ENGSTD_TEST_POWERSHELL=powershell` (5.1).
   - `.github/dependabot.yml` (github-actions et pip).
   - `.gitlab-ci.yml` (image python, `GIT_DEPTH: 0`).
   - SHA vérifiés le 2026-12-04 par `git ls-remote` :

     | Action | Version | SHA |
     |---|---|---|
     | checkout | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
     | setup-python | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
     | upload-artifact | v7.0.2 | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
     | codeql-action/upload-sarif | v4.39.5 | `915412ff23e8b7659517e607487dbeae018f2934` (commit, tag annoté) |
3. **Versionnage** :
   - `CHANGELOG.md` ;
   - `docs/development/versioning.md` : semver, politique de compatibilité, verrou par projet ;
   - `docs/getting-started/migration-1.x-to-2.0.md`, qui doit couvrir :
     - la correspondance des anciens verdicts : GO WITH CONDITIONS devient GO_WITH_CONDITIONS, NO-GO devient NO_GO ;
     - `engstd profile migrate --output` ;
     - le rapport de `full-audit`, qui devient un dossier ;
     - les toutes premières installations 1.x à plat (racine du projet), seulement signalées et à nettoyer à la main ;
     - les options `--allow-major` et `--on-modified`.
4. **Documentation** :
   - réécrire le `README.md` : tableau des 12 skills distribuées, options d'installation, verrou, mise à jour, désinstallation ;
   - `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md` (garder la licence MIT existante) ;
   - `docs/getting-started/`, `docs/controls/` (README, adding-a-control, legacy-mapping), `docs/technology-packs/`, `docs/audits/` (dont la maturité), `docs/ci-cd/` et `docs/development/`.
5. **Traduire en français, avec les identifiants de contrôle**, les fichiers encore en anglais :
   - `core/policies/security-policy.md` et `quality-policy.md` ;
   - `core/checklists/production.md` ;
   - `core/quality-gates/pipeline-policy.md` et `commands.example.md` ;
   - `core/standards/README.md` et `source-register.md`.
6. **Corrections ponctuelles** :
   - `docs/assessment/implementation-plan.md` cite une option `--write` qui n'existe pas : la commande réelle est
     `profile migrate --output` ;
   - ajouter à `current-state.md` le bug 1.x corrigé : la détection de checkstyle cherchait le mauvais nom de
     plugin, désormais `maven-checkstyle-plugin`.
7. **`CLAUDE.md` racine** : le réécrire pour la V2. Il décrit encore la 1.x et affirme à tort que tout le contenu est
   en français. Y mettre :
   - l'architecture ;
   - la commande de tests ;
   - la parité obligatoire entre `install.sh` et `install.ps1` ;
   - la synchronisation des listes de skills avec `integration.yml`.
8. **Clôture** :
   - tout relancer, tests compris ;
   - écrire `docs/assessment/v2-implementation-report.md`, avec :
     - les résultats exacts et la liste NOT_RUN ;
     - les décisions D1–D8, plus celles listées en 5 ci-dessous ;
     - l'information sur le blocage de `pwsh` ;
   - proposer un découpage des commits avant fusion ;
   - ne rien fusionner, étiqueter ni pousser sur `main` sans accord explicite.

## 5. Décisions prises hors D1–D8, à consigner dans le rapport final

- **D9** : skills réécrites en français. Leurs descriptions portent des mots-clés français et anglais pour le
  déclenchement.
- **Périmètre par type d'audit** :
  - security-audit couvre les domaines security et devsecops ;
  - architecture-review couvre architecture et les contrôles `profile:*` ;
  - performance-audit et testing-audit couvrent leur domaine ;
  - code-review et ai-code-challenge sont en mode « evidence », limité aux contrôles avec preuve ;
  - les autres audits couvrent tout ce qui est applicable ;
  - `--control` est prioritaire sur `--domain` ;
  - une preuve fournie hors périmètre est toujours réintégrée.
- `install.sh` impose `LC_ALL=C`, pour un tri et des classes de caractères identiques à `install.ps1`.
- `install.ps1` est en ASCII avec BOM. Ses textes accentués passent par des séquences `\uXXXX` (fonction `T`), afin
  que les fichiers générés soient identiques à ceux de bash. Les blocs `CLAUDE.md` et `.gitignore` sont traités en
  Latin-1 pour préserver les octets existants.
- Variables d'environnement :
  - `ENGSTD_INSTALL_FAIL_AFTER` sert à injecter une panne et est réservée aux tests ;
  - `ENGSTD_INSTALL_REPO_URL` permet un miroir et n'accepte que `https://` ou `file://` ;
  - `ENGSTD_TEST_BASH` et `ENGSTD_TEST_POWERSHELL` choisissent les interpréteurs utilisés par les tests.
- PyYAML est épinglé pour la CI avec ses empreintes : 6.0.3 sous Python 3.9, 6.0.4 à partir de 3.10. Python 3.9 reste
  pris en charge, par exemple parce que c'est le Python par défaut de RHEL 9.

## 6. Points d'attention

- Contraintes de la mission à garder en tête :
  - ne jamais présenter une fonctionnalité planifiée comme disponible ;
  - un contrôle non exécuté est NOT_RUN, jamais PASS ;
  - aucune certification revendiquée ;
  - ne supprimer aucun composant sans justification documentée ;
  - demander validation avant toute opération destructive, tout changement incompatible ou toute décision irréversible ;
  - ne jamais modifier un projet utilisateur pendant les tests : tout se fait dans des dossiers temporaires.
- `tests/test_fitness_cli.py` contient de faux secrets volontaires (clé AWS d'exemple, en-tête de clé privée tronqué)
  pour tester le masquage. Ce ne sont pas de vrais secrets.
- Les installateurs installent ce qui est **poussé** sur GitHub, pas la copie locale. Pour essayer la V2 sur un
  projet sans fusionner, utiliser `--source <copie locale du dépôt>` ou `--ref feature/v2-engineering-platform`.
