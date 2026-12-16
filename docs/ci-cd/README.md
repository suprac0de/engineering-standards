# CI/CD

Deux sujets distincts :

1. **La CI des projets qui adoptent le framework** : exécuter le quality gate à la version verrouillée.
2. **La CI du dépôt `engineering-standards` lui-même** : tester le moteur, le catalogue et les installateurs.

## 1. Quality gate dans un projet

Modèles prêts à l'emploi et procédure :
[`engineering-framework/integrations/ci/README.md`](../../engineering-framework/integrations/ci/README.md)
(GitHub Actions avec envoi SARIF vers code scanning, GitLab CI avec artefacts).

Résumé :

- installer une version publiée avec `--track-project-config` et versionner `engineering-framework/project/` ;
- le job lit `framework.lock`, clone le framework au tag, vérifie le commit, réinstalle, installe PyYAML avec
  empreintes, lance `engstd gate --out engstd-reports` ;
- `0` = `GO` ou `GO_WITH_CONDITIONS`, `1` = `NO_GO`, `3` = `INSUFFICIENT_EVIDENCE` (toléré seulement si
  `ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE=true`, pendant l'adoption), `2` = erreur de configuration.

Choisir la politique de gate : `quality.gate_policy` du profil (`default`, `strict`, `internal`), sinon selon le
niveau de risque calculé ([`core/quality-gates/policies/`](../../engineering-framework/core/quality-gates/policies/default.yml)).
Une exception approuvée et non expirée (`project/exceptions.yml`) rend un blocage conditionnel ; elle n'en change
jamais le statut, et son expiration le rend de nouveau bloquant.

Adoption progressive recommandée :

1. lancer le gate sans bloquer (`ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE=true`) et outiller les checks `NOT_RUN` ;
2. traiter les `FAIL` ou les couvrir par des exceptions datées et approuvées ;
3. repasser `ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE` à `false` et rendre le job obligatoire (protection de branche).

## 2. CI du dépôt

| Fichier | Contenu |
|---|---|
| [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) | Ubuntu 24.04, macOS 15, Windows 2025 avec Python 3.13, et Ubuntu avec Python 3.9 (version minimale annoncée) |
| [`.gitlab-ci.yml`](../../.gitlab-ci.yml) | mêmes vérifications sous Linux (image `python:3.13-trixie` épinglée par empreinte) |
| [`.github/dependabot.yml`](../../.github/dependabot.yml) | mises à jour hebdomadaires des actions et de PyYAML |

Étapes : PyYAML installé avec `--require-hashes` (`engineering-framework/tools/requirements-ci.txt`), `engstd validate
--strict`, vérification des empreintes 1.x (historique complet, `fetch-depth: 0`), syntaxe de `install.sh`,
`shellcheck` (Linux), syntaxe de `install.ps1` par le parseur PowerShell (7, et 5.1 sous Windows), tous les tests,
puis une seconde passe des tests de `install.ps1` sous Windows PowerShell 5.1.

Particularités :

- **Windows** : les tests de `install.sh` utilisent Git Bash (`ENGSTD_TEST_BASH`) ; le `bash.exe` du PATH peut être
  celui de WSL, qui ne voit pas les chemins Windows.
- **macOS** : les tests de `install.sh` utilisent `/bin/bash` (bash 3.2), la version minimale prise en charge.
- **Sécurité** : `permissions: contents: read`, `persist-credentials: false`, actions épinglées par SHA de commit,
  aucune expression `${{ }}` dans un script, aucun secret.
- Les actions épinglées dans `ci.yml` et dans le modèle `integrations/ci/github-actions.yml` doivent avoir le même
  SHA (`tests/test_ci_templates.py`) : une mise à jour Dependabot de `ci.yml` échoue tant que le modèle n'est pas
  aligné.
