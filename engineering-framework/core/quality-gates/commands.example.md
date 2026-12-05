# Exemples de commandes — à adapter au dépôt et aux versions

Ne pas copier sans vérifier. Examiner d'abord les scripts du gestionnaire de paquets, le wrapper Maven ou Gradle et
l'environnement de CI. L'installateur génère `quality-gates/commands.md` à partir des outils réellement détectés dans
le projet ; ce fichier-ci reste le modèle générique.

`engstd gate` exécute lui-même les checks déclarés dans `core/quality-gates/checks.yml` et dans les packs, lorsque
l'outil est présent ; l'identifiant du check correspondant est indiqué entre parenthèses. Un outil absent donne
`NOT_RUN`.

## Java / Maven
- `./mvnw -B verify` (`java.maven.verify`)
- `./mvnw -B -DskipTests=false test`
- `./mvnw -B compile spotbugs:check` (`java.maven.spotbugs`, seulement si le plugin est configuré)
- `./mvnw -B checkstyle:check` (`java.maven.checkstyle`, seulement si `maven-checkstyle-plugin` est configuré)
- `./mvnw -B spotless:check` (`java.maven.spotless`, seulement si le plugin est configuré)

## Java / Gradle
- `./gradlew test`
- `./gradlew check`
- `./gradlew build` (`java.gradle.build`)

## Angular
- `npm ci`
- `npm run lint` (`angular.lint`, si le script existe)
- `npm test -- --watch=false` (`angular.test` ; à adapter à l'outil de test)
- `npm run build` (`angular.build` ; à adapter au script de build de production réel)
- `npx tsc --noEmit -p tsconfig.app.json` (`angular.typecheck`, si le projet fournit un tsconfig adapté)

## Sécurité et chaîne d'approvisionnement
- `gitleaks detect --source . --redact` (`core.secrets.gitleaks`)
- `semgrep scan --config p/default --error .` (`core.sast.semgrep` ; une configuration `.semgrep.yml` du projet
  est prioritaire)
- `trivy fs --scanners vuln,misconfig,secret .` (`core.deps.trivy` et `core.iac.trivy-config` séparent
  vulnérabilités et configuration)
- `trivy image <image:tag>`
- `trivy fs --format cyclonedx --output sbom.cdx.json .` (`core.sbom.trivy` : nomenclature logicielle à archiver)
- `zap-baseline.py -t <url-de-recette-autorisée>` (`core.dast.zap` ; cible autorisée uniquement)
- Analyse SonarQube ou SonarCloud par l'intégration CI configurée (`core.sonarqube.scan`).

## Règles
- Épingler les versions des outils en CI quand c'est possible.
- Conserver les rapports lisibles par machine comme artefacts de CI.
- Faire échouer le build sur des seuils convenus, pas sur chaque avertissement informatif.
- Établir une base des findings existants ; empêcher d'abord l'apparition de nouveaux findings critiques ou élevés.
- Ne jamais afficher la valeur d'un secret dans les journaux de CI.
