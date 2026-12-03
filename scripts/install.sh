#!/usr/bin/env bash
# Install the Engineering Quality & Security Framework into one project.
#
# Usage:
#   ./install.sh <path-to-project-root>
#
# Adds exactly two things to the target project's root, to keep its own tree
# clean:
#   - .claude/skills/*   (required location for Claude Code to find skills)
#   - engineering-framework/   (everything else: policies, checklists,
#     standards, templates, architecture, quality-gates, backend-spring,
#     frontend-angular, project/project-profile.yml, CLAUDE.md)
# Safe to re-run to update: both are always refreshed, except
# engineering-framework/project/project-profile.yml, which is created only if
# missing and never overwritten afterward.
#
# project-profile.yml:
#   - Created only if missing.
#   - On creation, version fields (java_version, spring_boot_version,
#     angular_version, typescript_version) and build_tool/package_manager are
#     auto-detected from the target project's pom.xml/build.gradle and
#     package.json, when found, and filled in automatically.
#   - Business/security fields (business_criticality, data_classification,
#     auth_model, sensitive_data, ownership...) can NOT be inferred from code
#     and are left as REPLACE_ME for a human to fill in deliberately.
#
# CLAUDE.md:
#   - The target project's own CLAUDE.md is created with a short pointer block
#     if missing, or gets that same block inserted/updated (between
#     <!-- engineering-framework:start/end --> markers) if it already exists —
#     the rest of an existing CLAUDE.md is never touched. The pointer links to
#     engineering-framework/CLAUDE.md, which holds the framework's own rules.
#
# .gitignore:
#   - The target project's own .gitignore gets a block inserted/updated
#     (between # engineering-framework:start/end markers) so the framework's
#     skills, engineering-framework/, and the audits/ folder where full-audit
#     writes its reports never end up on the project's remote repo. The rest
#     of an existing .gitignore is never touched.
#
# engineering-framework/quality-gates/commands.md:
#   - Generated fresh on every run (not a template to hand-edit) from what is
#     actually detected in the target repo: Maven vs Gradle (and which of
#     checkstyle/spotbugs/jacoco/spotless are configured), npm/pnpm/yarn (and
#     which package.json scripts exist), and which CI system's config file is
#     present. commands.example.md stays untouched as the generic reference.

set -euo pipefail

REPO_URL="https://github.com/suprac0de/engineering-standards.git"
TARGET="${1:-}"

if [ -z "$TARGET" ]; then
  echo "Usage: $0 <path-to-project-root>"
  exit 1
fi

[ -d "$TARGET" ] || { echo "Target directory not found: $TARGET"; exit 1; }

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

git clone --depth 1 "$REPO_URL" "$TMP/fw" >/dev/null

mkdir -p "$TARGET/.claude/skills"
cp -r "$TMP/fw/.claude/skills/." "$TARGET/.claude/skills/"

mkdir -p "$TARGET/engineering-framework"
for dir in policies checklists standards templates architecture quality-gates backend-spring frontend-angular audits; do
  mkdir -p "$TARGET/engineering-framework/$dir"
  cp -r "$TMP/fw/engineering-framework/$dir/." "$TARGET/engineering-framework/$dir/"
done
cp "$TMP/fw/engineering-framework/CLAUDE.md" "$TARGET/engineering-framework/CLAUDE.md"

# --- detect build tool / package manager / CI, used below for both the
# project profile (on first creation) and quality-gates/commands.md (always) -
POM=""
for c in "$TARGET/pom.xml" "$TARGET/backend/pom.xml"; do
  [ -f "$c" ] && POM="$c" && break
done
GRADLE=""
for c in "$TARGET/build.gradle" "$TARGET/build.gradle.kts" "$TARGET/backend/build.gradle" "$TARGET/backend/build.gradle.kts"; do
  [ -f "$c" ] && GRADLE="$c" && break
done
PKG=""
for c in "$TARGET/package.json" "$TARGET/frontend/package.json"; do
  [ -f "$c" ] && PKG="$c" && break
done

PACKAGE_MANAGER="npm"
PKG_DIR=""
if [ -n "$PKG" ]; then
  PKG_DIR="$(dirname "$PKG")"
  if [ -f "$PKG_DIR/pnpm-lock.yaml" ]; then
    PACKAGE_MANAGER="pnpm"
  elif [ -f "$PKG_DIR/yarn.lock" ]; then
    PACKAGE_MANAGER="yarn"
  fi
fi

CI_SYSTEMS=()
compgen -G "$TARGET/.github/workflows/*.yml" >/dev/null 2>&1 && CI_SYSTEMS+=("GitHub Actions (.github/workflows/)")
compgen -G "$TARGET/.github/workflows/*.yaml" >/dev/null 2>&1 && CI_SYSTEMS+=("GitHub Actions (.github/workflows/)")
[ -f "$TARGET/.gitlab-ci.yml" ] && CI_SYSTEMS+=("GitLab CI (.gitlab-ci.yml)")
[ -f "$TARGET/Jenkinsfile" ] && CI_SYSTEMS+=("Jenkins (Jenkinsfile)")
[ -f "$TARGET/azure-pipelines.yml" ] && CI_SYSTEMS+=("Azure Pipelines (azure-pipelines.yml)")
[ -f "$TARGET/.circleci/config.yml" ] && CI_SYSTEMS+=("CircleCI (.circleci/config.yml)")
[ -f "$TARGET/bitbucket-pipelines.yml" ] && CI_SYSTEMS+=("Bitbucket Pipelines (bitbucket-pipelines.yml)")
# De-duplicate (both *.yml and *.yaml GitHub Actions checks can both match).
if [ "${#CI_SYSTEMS[@]}" -gt 0 ]; then
  mapfile -t CI_SYSTEMS < <(printf '%s\n' "${CI_SYSTEMS[@]}" | sort -u)
fi

maven_has_plugin() { [ -n "$POM" ] && grep -q "$1" "$POM"; }
gradle_has_plugin() { [ -n "$GRADLE" ] && grep -qE "$1" "$GRADLE"; }
npm_has_script() { [ -n "$PKG" ] && grep -qE "\"$1\"[[:space:]]*:" "$PKG"; }

# --- engineering-framework/project/project-profile.yml -----------------------
mkdir -p "$TARGET/engineering-framework/project"
PROFILE="$TARGET/engineering-framework/project/project-profile.yml"

if [ ! -f "$PROFILE" ]; then
  cp "$TMP/fw/engineering-framework/project/project-profile.yml" "$PROFILE"
  echo "Created engineering-framework/project/project-profile.yml."

  set_field() {
    # set_field <field-name-in-yaml> <value>
    local field="$1" value="$2" esc_value
    [ -n "$value" ] || return 0
    esc_value=$(printf '%s' "$value" | sed -e 's/[\/&]/\\&/g')
    sed -i.bak "s/${field}: \"REPLACE_ME\"/${field}: \"${esc_value}\"/" "$PROFILE" && rm -f "$PROFILE.bak"
  }

  if [ -n "$POM" ]; then
    JAVA_VERSION=$(grep -m1 -oE '<java\.version>[^<]+' "$POM" | sed -E 's/<java\.version>//')
    [ -z "$JAVA_VERSION" ] && JAVA_VERSION=$(grep -m1 -oE '<maven\.compiler\.release>[^<]+' "$POM" | sed -E 's/<maven\.compiler\.release>//')
    SPRING_BOOT_VERSION=$(grep -A5 'spring-boot-starter-parent' "$POM" | grep -m1 -oE '<version>[^<]+' | sed -E 's/<version>//')

    set_field "java_version" "$JAVA_VERSION"
    set_field "spring_boot_version" "$SPRING_BOOT_VERSION"
    sed -i.bak 's/build_tool: "REPLACE_ME"/build_tool: "Maven"/' "$PROFILE" 2>/dev/null && rm -f "$PROFILE.bak" || true
    [ -n "$JAVA_VERSION" ] && echo "  Detected Java $JAVA_VERSION from $POM"
    [ -n "$SPRING_BOOT_VERSION" ] && echo "  Detected Spring Boot $SPRING_BOOT_VERSION from $POM"
  elif [ -n "$GRADLE" ]; then
    sed -i.bak 's/build_tool: "Maven"/build_tool: "Gradle"/' "$PROFILE" && rm -f "$PROFILE.bak"
    echo "  Detected Gradle build at $GRADLE - set build_tool to Gradle. Java/Spring Boot versions were not auto-parsed for Gradle; fill them manually."
  fi

  if [ -n "$PKG" ]; then
    ANGULAR_VERSION=$(grep -m1 -oE '"@angular/core"[[:space:]]*:[[:space:]]*"[^"]+"' "$PKG" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
    TS_VERSION=$(grep -m1 -oE '"typescript"[[:space:]]*:[[:space:]]*"[^"]+"' "$PKG" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)

    set_field "angular_version" "$ANGULAR_VERSION"
    set_field "typescript_version" "$TS_VERSION"

    if [ "$PACKAGE_MANAGER" != "npm" ]; then
      sed -i.bak "s/package_manager: \"npm\"/package_manager: \"$PACKAGE_MANAGER\"/" "$PROFILE" && rm -f "$PROFILE.bak"
    fi
    [ -n "$ANGULAR_VERSION" ] && echo "  Detected Angular $ANGULAR_VERSION from $PKG"
    [ -n "$TS_VERSION" ] && echo "  Detected TypeScript $TS_VERSION from $PKG"
  fi

  if [ "${#CI_SYSTEMS[@]}" -gt 0 ]; then
    CI_JOINED=$(printf '%s, ' "${CI_SYSTEMS[@]}")
    CI_JOINED="${CI_JOINED%, }"
    set_field "ci" "$CI_JOINED"
    echo "  Detected CI: $CI_JOINED"
  fi

  echo "Business/security fields (business_criticality, data_classification, auth_model, ownership...) cannot be inferred from code - fill them in by hand before relying on the skills."
else
  echo "engineering-framework/project/project-profile.yml already exists - left untouched."
fi

# --- CLAUDE.md pointer in the target project's own CLAUDE.md ----------------
CLAUDE_MD="$TARGET/CLAUDE.md"
BLOCK=$(cat <<'EOF'
<!-- engineering-framework:start -->
## Engineering Quality & Security Framework
This project uses the shared engineering framework, nested under `engineering-framework/` to keep this tree clean. Read `engineering-framework/CLAUDE.md` for the governance rules (mission, verification, completion report, authority) before non-trivial backend/frontend work. Skills are under `.claude/skills/`: `spring-boot-baseline`, `angular-baseline` (implementation), `code-review`, `security-audit`, `architecture-review`, `full-audit`, `release-readiness`, `remediate-findings` (independent review - never self-approved).
<!-- engineering-framework:end -->
EOF
)

if [ ! -f "$CLAUDE_MD" ]; then
  printf '%s\n' "$BLOCK" > "$CLAUDE_MD"
  echo "Created CLAUDE.md with a pointer to engineering-framework/CLAUDE.md."
elif grep -q '<!-- engineering-framework:start -->' "$CLAUDE_MD"; then
  awk -v block="$BLOCK" '
    BEGIN{inblock=0}
    /<!-- engineering-framework:start -->/{print block; inblock=1; next}
    /<!-- engineering-framework:end -->/{inblock=0; next}
    inblock{next}
    {print}
  ' "$CLAUDE_MD" > "$CLAUDE_MD.tmp" && mv "$CLAUDE_MD.tmp" "$CLAUDE_MD"
  echo "Updated the framework pointer block in the existing CLAUDE.md (rest left untouched)."
else
  printf '\n%s\n' "$BLOCK" >> "$CLAUDE_MD"
  echo "Appended a pointer block to the existing CLAUDE.md (nothing else changed)."
fi

# --- .gitignore: keep the framework and audit reports out of the remote -----
GITIGNORE="$TARGET/.gitignore"
GIT_BLOCK=$(cat <<'EOF'
# engineering-framework:start
# Engineering Quality & Security Framework: local tooling and generated
# reports, not project source - kept out of the remote.
.claude/skills/spring-boot-baseline/
.claude/skills/angular-baseline/
.claude/skills/code-review/
.claude/skills/security-audit/
.claude/skills/architecture-review/
.claude/skills/full-audit/
.claude/skills/release-readiness/
.claude/skills/remediate-findings/
engineering-framework/
audits/
# engineering-framework:end
EOF
)

if [ ! -f "$GITIGNORE" ]; then
  printf '%s\n' "$GIT_BLOCK" > "$GITIGNORE"
  echo "Created .gitignore to keep the framework and audits/ out of the remote repo."
elif grep -q '# engineering-framework:start' "$GITIGNORE"; then
  awk -v block="$GIT_BLOCK" '
    BEGIN{inblock=0}
    /# engineering-framework:start/{print block; inblock=1; next}
    /# engineering-framework:end/{inblock=0; next}
    inblock{next}
    {print}
  ' "$GITIGNORE" > "$GITIGNORE.tmp" && mv "$GITIGNORE.tmp" "$GITIGNORE"
  echo "Updated the framework block in the existing .gitignore (rest left untouched)."
else
  printf '\n%s\n' "$GIT_BLOCK" >> "$GITIGNORE"
  echo "Appended a block to the existing .gitignore (nothing else changed)."
fi

# --- engineering-framework/quality-gates/commands.md (auto-generated) ------
CMDS="$TARGET/engineering-framework/quality-gates/commands.md"
{
  echo "# Quality gate commands - auto-detected for this project"
  echo
  echo "Generated by the install script from what is actually present in this"
  echo "repository. Do not hand-edit: rerun the install script to refresh it."
  echo "Project-specific notes belong in \`commands.example.md\` or elsewhere."
  echo

  if [ -n "$POM" ]; then
    echo "## Backend: Maven"
    echo "Detected: \`${POM#"$TARGET"/}\`"
    echo "- \`./mvnw -B -DskipTests=false test\`"
    echo "- \`./mvnw -B verify\`"
    if maven_has_plugin "checkstyle-maven-plugin"; then
      echo "- \`./mvnw -B checkstyle:check\`"
    else
      echo "- checkstyle-maven-plugin not found in pom.xml - add it to enable this gate."
    fi
    if maven_has_plugin "spotbugs-maven-plugin"; then
      echo "- \`./mvnw -B spotbugs:check\`"
    else
      echo "- spotbugs-maven-plugin not found in pom.xml - add it to enable this gate."
    fi
    if maven_has_plugin "jacoco-maven-plugin"; then
      echo "- \`./mvnw -B jacoco:report\`"
    else
      echo "- jacoco-maven-plugin not found in pom.xml - add it for coverage reports."
    fi
    if maven_has_plugin "spotless-maven-plugin"; then
      echo "- \`./mvnw -B spotless:check\`"
    fi
    echo
  fi

  if [ -n "$GRADLE" ]; then
    echo "## Backend: Gradle"
    echo "Detected: \`${GRADLE#"$TARGET"/}\`"
    echo "- \`./gradlew test\`"
    echo "- \`./gradlew build\`"
    if gradle_has_plugin "checkstyle"; then
      echo "- \`./gradlew checkstyleMain checkstyleTest\`"
    else
      echo "- checkstyle plugin not found in $GRADLE - add it to enable this gate."
    fi
    if gradle_has_plugin "spotbugs"; then
      echo "- \`./gradlew spotbugsMain\`"
    else
      echo "- spotbugs plugin not found in $GRADLE - add it to enable this gate."
    fi
    if gradle_has_plugin "jacoco"; then
      echo "- \`./gradlew jacocoTestReport\`"
    else
      echo "- jacoco plugin not found in $GRADLE - add it for coverage reports."
    fi
    echo
  fi

  if [ -z "$POM" ] && [ -z "$GRADLE" ]; then
    echo "## Backend"
    echo "No pom.xml or build.gradle(.kts) found at the detected locations - no backend build tool detected."
    echo
  fi

  if [ -n "$PKG" ]; then
    echo "## Frontend: $PACKAGE_MANAGER"
    echo "Detected: \`${PKG#"$TARGET"/}\`"
    case "$PACKAGE_MANAGER" in
      pnpm) INSTALL_CMD="pnpm install --frozen-lockfile"; RUN_PREFIX="pnpm run" ;;
      yarn) INSTALL_CMD="yarn install --frozen-lockfile"; RUN_PREFIX="yarn" ;;
      *) INSTALL_CMD="npm ci"; RUN_PREFIX="npm run" ;;
    esac
    echo "- \`$INSTALL_CMD\`"
    if npm_has_script "lint"; then
      echo "- \`$RUN_PREFIX lint\`"
    else
      echo "- no \"lint\" script found in package.json - add one to enable this gate."
    fi
    if npm_has_script "test"; then
      echo "- \`$RUN_PREFIX test -- --watch=false\` (adapt the flag to the actual test runner)"
    else
      echo "- no \"test\" script found in package.json."
    fi
    if npm_has_script "build"; then
      echo "- \`$RUN_PREFIX build\`"
    else
      echo "- no \"build\" script found in package.json."
    fi
    [ -f "$PKG_DIR/tsconfig.json" ] && echo "- \`npx tsc --noEmit\`"
    echo
  else
    echo "## Frontend"
    echo "No package.json found at the detected locations - no frontend package manager detected."
    echo
  fi

  echo "## CI"
  if [ "${#CI_SYSTEMS[@]}" -gt 0 ]; then
    echo "Detected in this repository:"
    for c in "${CI_SYSTEMS[@]}"; do
      echo "- $c"
    done
  else
    echo "No CI configuration file detected in this repository. Add one and wire the commands above into it before treating any gate as enforced - see \`quality-gates/pipeline-policy.md\`."
  fi
  echo

  echo "## Security and supply chain (not auto-detected - wire deliberately)"
  echo "- \`trivy fs --scanners vuln,misconfig,secret .\`"
  echo "- \`trivy image <image:tag>\`"
  echo "- \`zap-baseline.py -t <authorized-staging-url>\` (authorized target only)"
  echo "- SonarQube/SonarCloud scan through the configured CI integration."
  echo "- Generate and archive an SBOM with the selected supported tool."
  echo

  echo "## Rules"
  echo "- Pin tool versions in CI where feasible."
  echo "- Preserve machine-readable reports as CI artifacts."
  echo "- Fail builds on agreed thresholds, not every informational warning."
  echo "- Baseline existing legacy findings; prevent new Critical/High findings first."
  echo "- Never print secret values in CI logs."
} > "$CMDS"
echo "Generated engineering-framework/quality-gates/commands.md from what was detected in this repository."

echo "Done. Installed into: $TARGET"
echo "Added: .claude/skills/, engineering-framework/ (including an auto-generated quality-gates/commands.md), a pointer block in CLAUDE.md, and a .gitignore block so none of this reaches the remote."
