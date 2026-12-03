# Example commands — adapt to repository and versions

Do not copy blindly. Check package scripts, Maven/Gradle wrapper and CI environment first.

## Java / Maven examples
- `./mvnw -B -DskipTests=false test`
- `./mvnw -B verify`
- `./mvnw -B spotbugs:check` (only if plugin configured)
- `./mvnw -B checkstyle:check` (only if plugin configured)

## Java / Gradle examples
- `./gradlew test`
- `./gradlew check`
- `./gradlew build`

## Angular examples
- `npm ci`
- `npm run lint` (if configured)
- `npm test -- --watch=false` (adapt to test runner)
- `npm run build` (adapt to actual production build script)
- `npx tsc --noEmit` (if project exposes a suitable tsconfig)

## Security and supply chain examples
- `trivy fs --scanners vuln,misconfig,secret .`
- `trivy image <image:tag>`
- `zap-baseline.py -t <authorized-staging-url>` (authorized target only)
- SonarQube/SonarCloud scan through the configured CI integration.
- Generate and archive an SBOM with the selected supported tool.

## Rules
- Pin tool versions in CI where feasible.
- Preserve machine-readable reports as CI artifacts.
- Fail builds on agreed thresholds, not every informational warning.
- Baseline existing legacy findings; prevent new Critical/High findings first.
- Never print secret values in CI logs.
