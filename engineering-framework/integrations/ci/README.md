# Modèles de CI pour les projets

Deux modèles exécutent le quality gate du framework (`engstd gate`) dans la CI d'un projet qui l'a adopté :

| Fichier | Plateforme | Rapports |
|---|---|---|
| [`github-actions.yml`](github-actions.yml) | GitHub Actions | artefact `engineering-standards-reports` + SARIF envoyé à GitHub code scanning |
| [`gitlab-ci.yml`](gitlab-ci.yml) | GitLab CI | artefact `engineering-standards-reports` (Markdown, JSON, SARIF) |

Les deux suivent la même procédure :

1. lire `engineering-framework/project/framework.lock` et refuser tout verrou qui ne désigne pas une version publiée
   (`ref: vX.Y.Z` et commit complet) ;
2. cloner le framework à ce tag et vérifier que le tag pointe toujours vers le commit du verrou (tag déplacé ⇒ échec) ;
3. réinstaller cette version avec `install.sh --expected-commit <commit>` (l'installateur revérifie le commit) ;
4. installer PyYAML depuis `tools/requirements-ci.txt` avec `pip --require-hashes` (version et empreintes épinglées) ;
5. lancer `engstd gate --out engstd-reports` et conserver les rapports, même en cas d'échec.

## Prérequis dans le projet

- **Installer une version publiée** (`install.sh --version X.Y.Z`, ou sans option quand un tag existe), **avec
  `--track-project-config`** (`-TrackProjectConfig` pour `install.ps1`). Cette option ajoute
  `!engineering-framework/project/` au bloc `.gitignore` : le profil, le verrou et les exceptions deviennent
  versionnables, le reste du framework reste ignoré et sera réinstallé par la CI.
- **Versionner `engineering-framework/project/`** : `project-profile.yml`, `framework.lock` et, selon les besoins,
  `exceptions.yml`, `quality-gates.yml`, `approvals.yml`, `architecture-rules.yml`.
- Un verrou `ref: "local"` (installation par `--source`) ou `ref: "main"` (aucune version publiée) est refusé par les
  modèles : réinstaller avec `--version X.Y.Z`, puis versionner le nouveau verrou.
- **Changer de version** : relancer l'installateur avec `--update` (ou `--version`), vérifier, puis versionner le
  verrou. La CI suit le verrou ; elle ne monte jamais de version d'elle-même.

## GitHub Actions

1. Copier `github-actions.yml` dans `.github/workflows/engineering-standards.yml`.
2. Ajouter, à l'emplacement indiqué, la préparation de la chaîne de build (JDK, Node…) : sans elle, les checks Maven,
   Gradle ou npm sont `NOT_RUN`. Épingler par SHA de commit toute action ajoutée.
3. L'envoi SARIF exige que code scanning soit disponible sur le dépôt : dépôt public, ou dépôt privé avec GitHub Code
   Security (anciennement Advanced Security). Sinon, l'étape échoue : la supprimer et se contenter de l'artefact.
   Les pull requests venant d'un fork ne reçoivent pas le droit d'écriture : l'envoi est ignoré pour elles.

Sécurité du modèle : jeton `contents: read` (plus `security-events: write` et `actions: read` pour le seul envoi
SARIF), `persist-credentials: false`, actions épinglées par SHA de commit, aucune expression `${{ }}` dans un script
(les valeurs passent par des variables d'environnement), déclencheur `pull_request` et jamais `pull_request_target`.
Les SHA sont ceux de la CI du dépôt `engineering-standards` ; un test vérifie qu'ils restent identiques.

## GitLab CI

1. Recopier le job dans le `.gitlab-ci.yml` du projet, ou dans un fichier versionné du projet inclus avec
   `include: - local: .gitlab/engineering-standards.yml`. Ne pas inclure directement
   `engineering-framework/integrations/ci/gitlab-ci.yml` : ce dossier est ignoré par git et absent du dépôt.
2. Le job utilise l'étape `test` ; l'adapter si le projet définit d'autres `stages`.
3. L'image `python:3.13-trixie` est épinglée par empreinte. Pour exécuter les checks de build, la remplacer par
   l'image de build du projet, qui doit fournir Python 3.9 ou plus récent, git et bash.
4. GitLab Free n'exploite pas le SARIF : les rapports restent disponibles en artefacts pendant 30 jours. Aucune
   conversion vers les formats de sécurité propres à GitLab n'est fournie.

## Variables

| Variable | Défaut | Rôle |
|---|---|---|
| `ENGSTD_ALLOW_INSUFFICIENT_EVIDENCE` | `false` | `true` : un verdict `INSUFFICIENT_EVIDENCE` (preuves manquantes, outils absents) ne fait pas échouer le job. Réservé à la période d'adoption ; le verdict reste affiché dans le journal et le rapport. `NO_GO` bloque toujours. |
| `ENGSTD_REPO_URL` | dépôt GitHub `engineering-standards` | Miroir du framework (`https://` ou `file://` uniquement), transmis à l'installateur par `ENGSTD_INSTALL_REPO_URL`. Le miroir doit porter les mêmes tags et commits : le commit du verrou est vérifié deux fois. |

Codes retour du gate : `0` pour `GO` ou `GO_WITH_CONDITIONS`, `1` pour `NO_GO`, `3` pour `INSUFFICIENT_EVIDENCE`,
`2` pour une erreur d'usage ou de configuration.

## Secrets

Les modèles n'utilisent aucun secret. Si un check en exige un (par exemple `SONAR_HOST_URL` et `SONAR_TOKEN` pour
`core.sonarqube.scan`) :

- GitHub : secret de dépôt ou d'environnement, transmis par `env:` à la seule étape « Quality gate » ;
- GitLab : variable CI/CD **protégée** et **masquée**, disponible seulement sur les branches protégées ;
- jamais dans le YAML, dans `engineering-framework/project/` ni dans un fichier du dépôt. Les pipelines de fork n'y
  ont pas accès : le check correspondant y est `NOT_RUN`.

## Limites

- L'étape PyYAML télécharge depuis PyPI : sans accès, configurer un miroir (`PIP_INDEX_URL`). Les empreintes restent
  vérifiées.
- Un check dont l'outil est absent de l'image (gitleaks, semgrep, trivy, sonar-scanner, mvn, npm…) est `NOT_RUN`, ce
  qui conduit en général à `INSUFFICIENT_EVIDENCE`. Installer les outils voulus dans l'image ou dans une étape dédiée.
- Mettre à jour les SHA d'actions et l'empreinte d'image avec Dependabot ou Renovate dans le projet, en vérifiant
  chaque nouvelle valeur.
