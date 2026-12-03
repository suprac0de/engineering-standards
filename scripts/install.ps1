<#
.SYNOPSIS
  Install the Engineering Quality & Security Framework into one project.

.EXAMPLE
  ./install.ps1 -TargetPath C:\workspace\MyProject

.NOTES
  Adds exactly two things to the target project's root, to keep its own tree
  clean:
    - .claude\skills\*   (required location for Claude Code to find skills)
    - engineering-framework\   (everything else: policies, checklists,
      standards, templates, architecture, quality-gates, backend-spring,
      frontend-angular, project\project-profile.yml, CLAUDE.md)
  Safe to re-run to update: both are always refreshed, except
  engineering-framework\project\project-profile.yml, which is created only if
  missing and never overwritten afterward.

  project-profile.yml:
    - Created only if missing.
    - On creation, version fields (java_version, spring_boot_version,
      angular_version, typescript_version) and build_tool/package_manager are
      auto-detected from the target project's pom.xml/build.gradle and
      package.json, when found, and filled in automatically.
    - Business/security fields (business_criticality, data_classification,
      auth_model, sensitive_data, ownership...) can NOT be inferred from code
      and are left as REPLACE_ME for a human to fill in deliberately.

  CLAUDE.md:
    - The target project's own CLAUDE.md is created with a short pointer block
      if missing, or gets that same block inserted/updated (between
      <!-- engineering-framework:start/end --> markers) if it already exists -
      the rest of an existing CLAUDE.md is never touched. The pointer links to
      engineering-framework\CLAUDE.md, which holds the framework's own rules.

  .gitignore:
    - The target project's own .gitignore gets a block inserted/updated
      (between # engineering-framework:start/end markers) so the framework's
      skills, engineering-framework\, and the audits\ folder where full-audit
      writes its reports never end up on the project's remote repo. The rest
      of an existing .gitignore is never touched.

  engineering-framework\quality-gates\commands.md:
    - Generated fresh on every run (not a template to hand-edit) from what is
      actually detected in the target repo: Maven vs Gradle (and which of
      checkstyle/spotbugs/jacoco are configured), npm/pnpm/yarn (and which
      package.json scripts exist), and which CI system's config file is
      present. commands.example.md stays untouched as the generic reference.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$TargetPath
)

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/suprac0de/engineering-standards.git"
$Tmp = Join-Path $env:TEMP ("engineering-standards-" + [System.Guid]::NewGuid())

function Set-ProfileField {
    param([string]$ProfilePath, [string]$Field, [string]$Value)
    if ([string]::IsNullOrWhiteSpace($Value)) { return }
    $content = Get-Content $ProfilePath -Raw
    $escapedValue = $Value -replace '\$', '$$$$'
    $content = $content -replace "$Field\: `"REPLACE_ME`"", "$Field`: `"$escapedValue`""
    Set-Content -Path $ProfilePath -Value $content -NoNewline
}

function Test-MavenPlugin {
    param([string]$PomPath, [string]$ArtifactId)
    if (-not $PomPath) { return $false }
    return (Get-Content $PomPath -Raw) -match [regex]::Escape($ArtifactId)
}

function Test-GradlePlugin {
    param([string]$GradlePath, [string]$Name)
    if (-not $GradlePath) { return $false }
    return (Get-Content $GradlePath -Raw) -match $Name
}

function Test-NpmScript {
    param([string]$PkgPath, [string]$ScriptName)
    if (-not $PkgPath) { return $false }
    return (Get-Content $PkgPath -Raw) -match "`"$ScriptName`"\s*:"
}

try {
    if (-not (Test-Path $TargetPath)) {
        throw "Target directory not found: $TargetPath"
    }

    git clone --depth 1 $RepoUrl $Tmp | Out-Null

    New-Item -ItemType Directory -Force -Path (Join-Path $TargetPath ".claude\skills") | Out-Null
    Copy-Item -Path (Join-Path $Tmp ".claude\skills\*") -Destination (Join-Path $TargetPath ".claude\skills") -Recurse -Force

    $fwRoot = Join-Path $TargetPath "engineering-framework"
    New-Item -ItemType Directory -Force -Path $fwRoot | Out-Null

    $dirs = @("policies", "checklists", "standards", "templates", "architecture", "quality-gates", "backend-spring", "frontend-angular", "audits")
    foreach ($d in $dirs) {
        New-Item -ItemType Directory -Force -Path (Join-Path $fwRoot $d) | Out-Null
        Copy-Item -Path (Join-Path $Tmp "engineering-framework\$d\*") -Destination (Join-Path $fwRoot $d) -Recurse -Force
    }
    Copy-Item -Path (Join-Path $Tmp "engineering-framework\CLAUDE.md") -Destination (Join-Path $fwRoot "CLAUDE.md") -Force

    # --- detect build tool / package manager / CI, used below for both the
    # project profile (on first creation) and quality-gates\commands.md (always)
    $pom = @((Join-Path $TargetPath "pom.xml"), (Join-Path $TargetPath "backend\pom.xml")) | Where-Object { Test-Path $_ } | Select-Object -First 1
    $gradle = @((Join-Path $TargetPath "build.gradle"), (Join-Path $TargetPath "build.gradle.kts"), (Join-Path $TargetPath "backend\build.gradle"), (Join-Path $TargetPath "backend\build.gradle.kts")) | Where-Object { Test-Path $_ } | Select-Object -First 1
    $pkg = @((Join-Path $TargetPath "package.json"), (Join-Path $TargetPath "frontend\package.json")) | Where-Object { Test-Path $_ } | Select-Object -First 1

    $packageManager = "npm"
    $pkgDir = $null
    if ($pkg) {
        $pkgDir = Split-Path $pkg -Parent
        if (Test-Path (Join-Path $pkgDir "pnpm-lock.yaml")) {
            $packageManager = "pnpm"
        } elseif (Test-Path (Join-Path $pkgDir "yarn.lock")) {
            $packageManager = "yarn"
        }
    }

    $ciSystems = @()
    if (Test-Path (Join-Path $TargetPath ".github\workflows")) {
        $workflowFiles = @(Get-ChildItem (Join-Path $TargetPath ".github\workflows") -Filter "*.yml" -ErrorAction SilentlyContinue) + @(Get-ChildItem (Join-Path $TargetPath ".github\workflows") -Filter "*.yaml" -ErrorAction SilentlyContinue)
        if ($workflowFiles.Count -gt 0) { $ciSystems += "GitHub Actions (.github/workflows/)" }
    }
    if (Test-Path (Join-Path $TargetPath ".gitlab-ci.yml")) { $ciSystems += "GitLab CI (.gitlab-ci.yml)" }
    if (Test-Path (Join-Path $TargetPath "Jenkinsfile")) { $ciSystems += "Jenkins (Jenkinsfile)" }
    if (Test-Path (Join-Path $TargetPath "azure-pipelines.yml")) { $ciSystems += "Azure Pipelines (azure-pipelines.yml)" }
    if (Test-Path (Join-Path $TargetPath ".circleci\config.yml")) { $ciSystems += "CircleCI (.circleci/config.yml)" }
    if (Test-Path (Join-Path $TargetPath "bitbucket-pipelines.yml")) { $ciSystems += "Bitbucket Pipelines (bitbucket-pipelines.yml)" }

    # --- engineering-framework\project\project-profile.yml -------------
    New-Item -ItemType Directory -Force -Path (Join-Path $fwRoot "project") | Out-Null
    $profileDest = Join-Path $fwRoot "project\project-profile.yml"

    if (-not (Test-Path $profileDest)) {
        Copy-Item -Path (Join-Path $Tmp "engineering-framework\project\project-profile.yml") -Destination $profileDest
        Write-Host "Created engineering-framework\project\project-profile.yml."

        if ($pom) {
            $pomContent = Get-Content $pom -Raw
            $javaVersion = [regex]::Match($pomContent, "<java\.version>([^<]+)").Groups[1].Value
            if (-not $javaVersion) { $javaVersion = [regex]::Match($pomContent, "<maven\.compiler\.release>([^<]+)").Groups[1].Value }
            $springBootVersion = [regex]::Match($pomContent, "spring-boot-starter-parent</artifactId>\s*<version>([^<]+)").Groups[1].Value

            Set-ProfileField $profileDest "java_version" $javaVersion
            Set-ProfileField $profileDest "spring_boot_version" $springBootVersion
            $content = Get-Content $profileDest -Raw
            $content = $content -replace 'build_tool: "REPLACE_ME"', 'build_tool: "Maven"'
            Set-Content -Path $profileDest -Value $content -NoNewline

            if ($javaVersion) { Write-Host "  Detected Java $javaVersion from $pom" }
            if ($springBootVersion) { Write-Host "  Detected Spring Boot $springBootVersion from $pom" }
        } elseif ($gradle) {
            $content = Get-Content $profileDest -Raw
            $content = $content -replace 'build_tool: "Maven"', 'build_tool: "Gradle"'
            Set-Content -Path $profileDest -Value $content -NoNewline
            Write-Host "  Detected Gradle build at $gradle - set build_tool to Gradle. Java/Spring Boot versions were not auto-parsed for Gradle; fill them manually."
        }

        if ($pkg) {
            $pkgContent = Get-Content $pkg -Raw
            $angularVersion = [regex]::Match($pkgContent, '"@angular/core"\s*:\s*"[^\d]*(\d+\.\d+\.\d+)').Groups[1].Value
            $tsVersion = [regex]::Match($pkgContent, '"typescript"\s*:\s*"[^\d]*(\d+\.\d+\.\d+)').Groups[1].Value

            Set-ProfileField $profileDest "angular_version" $angularVersion
            Set-ProfileField $profileDest "typescript_version" $tsVersion

            if ($packageManager -ne "npm") {
                $content = Get-Content $profileDest -Raw
                $content = $content -replace 'package_manager: "npm"', "package_manager: `"$packageManager`""
                Set-Content -Path $profileDest -Value $content -NoNewline
            }

            if ($angularVersion) { Write-Host "  Detected Angular $angularVersion from $pkg" }
            if ($tsVersion) { Write-Host "  Detected TypeScript $tsVersion from $pkg" }
        }

        if ($ciSystems.Count -gt 0) {
            $ciJoined = $ciSystems -join ", "
            Set-ProfileField $profileDest "ci" $ciJoined
            Write-Host "  Detected CI: $ciJoined"
        }

        Write-Host "Business/security fields (business_criticality, data_classification, auth_model, ownership...) cannot be inferred from code - fill them in by hand before relying on the skills."
    } else {
        Write-Host "engineering-framework\project\project-profile.yml already exists - left untouched."
    }

    # --- CLAUDE.md pointer in the target project's own CLAUDE.md -------
    $claudeMdDest = Join-Path $TargetPath "CLAUDE.md"
    $block = @"
<!-- engineering-framework:start -->
## Engineering Quality & Security Framework
This project uses the shared engineering framework, nested under ``engineering-framework/`` to keep this tree clean. Read ``engineering-framework/CLAUDE.md`` for the governance rules (mission, verification, completion report, authority) before non-trivial backend/frontend work. Skills are under ``.claude/skills/``: ``spring-boot-baseline``, ``angular-baseline`` (implementation), ``code-review``, ``security-audit``, ``architecture-review``, ``full-audit``, ``release-readiness``, ``remediate-findings`` (independent review - never self-approved).
<!-- engineering-framework:end -->
"@

    if (-not (Test-Path $claudeMdDest)) {
        Set-Content -Path $claudeMdDest -Value $block
        Write-Host "Created CLAUDE.md with a pointer to engineering-framework/CLAUDE.md."
    } else {
        $existing = Get-Content $claudeMdDest -Raw
        if ($existing -match '(?s)<!-- engineering-framework:start -->.*?<!-- engineering-framework:end -->') {
            $updated = [regex]::Replace($existing, '(?s)<!-- engineering-framework:start -->.*?<!-- engineering-framework:end -->', { param($m) $block })
            Set-Content -Path $claudeMdDest -Value $updated -NoNewline
            Write-Host "Updated the framework pointer block in the existing CLAUDE.md (rest left untouched)."
        } else {
            Add-Content -Path $claudeMdDest -Value "`n$block"
            Write-Host "Appended a pointer block to the existing CLAUDE.md (nothing else changed)."
        }
    }

    # --- .gitignore: keep the framework and audit reports out of the remote
    $gitignoreDest = Join-Path $TargetPath ".gitignore"
    $gitBlock = @"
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
"@

    if (-not (Test-Path $gitignoreDest)) {
        Set-Content -Path $gitignoreDest -Value $gitBlock
        Write-Host "Created .gitignore to keep the framework and audits/ out of the remote repo."
    } else {
        $existingGitignore = Get-Content $gitignoreDest -Raw
        if ($existingGitignore -match '(?s)# engineering-framework:start.*?# engineering-framework:end') {
            $updatedGitignore = [regex]::Replace($existingGitignore, '(?s)# engineering-framework:start.*?# engineering-framework:end', { param($m) $gitBlock })
            Set-Content -Path $gitignoreDest -Value $updatedGitignore -NoNewline
            Write-Host "Updated the framework block in the existing .gitignore (rest left untouched)."
        } else {
            Add-Content -Path $gitignoreDest -Value "`n$gitBlock"
            Write-Host "Appended a block to the existing .gitignore (nothing else changed)."
        }
    }

    # --- engineering-framework\quality-gates\commands.md (auto-generated)
    $cmdsPath = Join-Path $fwRoot "quality-gates\commands.md"
    $lines = New-Object System.Collections.Generic.List[string]
    $lines.Add("# Quality gate commands - auto-detected for this project")
    $lines.Add("")
    $lines.Add("Generated by the install script from what is actually present in this")
    $lines.Add("repository. Do not hand-edit: rerun the install script to refresh it.")
    $lines.Add("Project-specific notes belong in ``commands.example.md`` or elsewhere.")
    $lines.Add("")

    if ($pom) {
        $pomRel = $pom.Substring($TargetPath.Length).TrimStart('\', '/')
        $lines.Add("## Backend: Maven")
        $lines.Add("Detected: ``$pomRel``")
        $lines.Add("- ``./mvnw -B -DskipTests=false test``")
        $lines.Add("- ``./mvnw -B verify``")
        if (Test-MavenPlugin $pom "checkstyle-maven-plugin") {
            $lines.Add("- ``./mvnw -B checkstyle:check``")
        } else {
            $lines.Add("- checkstyle-maven-plugin not found in pom.xml - add it to enable this gate.")
        }
        if (Test-MavenPlugin $pom "spotbugs-maven-plugin") {
            $lines.Add("- ``./mvnw -B spotbugs:check``")
        } else {
            $lines.Add("- spotbugs-maven-plugin not found in pom.xml - add it to enable this gate.")
        }
        if (Test-MavenPlugin $pom "jacoco-maven-plugin") {
            $lines.Add("- ``./mvnw -B jacoco:report``")
        } else {
            $lines.Add("- jacoco-maven-plugin not found in pom.xml - add it for coverage reports.")
        }
        if (Test-MavenPlugin $pom "spotless-maven-plugin") {
            $lines.Add("- ``./mvnw -B spotless:check``")
        }
        $lines.Add("")
    }

    if ($gradle) {
        $gradleRel = $gradle.Substring($TargetPath.Length).TrimStart('\', '/')
        $lines.Add("## Backend: Gradle")
        $lines.Add("Detected: ``$gradleRel``")
        $lines.Add("- ``./gradlew test``")
        $lines.Add("- ``./gradlew build``")
        if (Test-GradlePlugin $gradle "checkstyle") {
            $lines.Add("- ``./gradlew checkstyleMain checkstyleTest``")
        } else {
            $lines.Add("- checkstyle plugin not found in $gradleRel - add it to enable this gate.")
        }
        if (Test-GradlePlugin $gradle "spotbugs") {
            $lines.Add("- ``./gradlew spotbugsMain``")
        } else {
            $lines.Add("- spotbugs plugin not found in $gradleRel - add it to enable this gate.")
        }
        if (Test-GradlePlugin $gradle "jacoco") {
            $lines.Add("- ``./gradlew jacocoTestReport``")
        } else {
            $lines.Add("- jacoco plugin not found in $gradleRel - add it for coverage reports.")
        }
        $lines.Add("")
    }

    if (-not $pom -and -not $gradle) {
        $lines.Add("## Backend")
        $lines.Add("No pom.xml or build.gradle(.kts) found at the detected locations - no backend build tool detected.")
        $lines.Add("")
    }

    if ($pkg) {
        $pkgRel = $pkg.Substring($TargetPath.Length).TrimStart('\', '/')
        $lines.Add("## Frontend: $packageManager")
        $lines.Add("Detected: ``$pkgRel``")
        switch ($packageManager) {
            "pnpm" { $installCmd = "pnpm install --frozen-lockfile"; $runPrefix = "pnpm run" }
            "yarn" { $installCmd = "yarn install --frozen-lockfile"; $runPrefix = "yarn" }
            default { $installCmd = "npm ci"; $runPrefix = "npm run" }
        }
        $lines.Add("- ``$installCmd``")
        if (Test-NpmScript $pkg "lint") {
            $lines.Add("- ``$runPrefix lint``")
        } else {
            $lines.Add("- no `"lint`" script found in package.json - add one to enable this gate.")
        }
        if (Test-NpmScript $pkg "test") {
            $lines.Add("- ``$runPrefix test -- --watch=false`` (adapt the flag to the actual test runner)")
        } else {
            $lines.Add("- no `"test`" script found in package.json.")
        }
        if (Test-NpmScript $pkg "build") {
            $lines.Add("- ``$runPrefix build``")
        } else {
            $lines.Add("- no `"build`" script found in package.json.")
        }
        if (Test-Path (Join-Path $pkgDir "tsconfig.json")) {
            $lines.Add("- ``npx tsc --noEmit``")
        }
        $lines.Add("")
    } else {
        $lines.Add("## Frontend")
        $lines.Add("No package.json found at the detected locations - no frontend package manager detected.")
        $lines.Add("")
    }

    $lines.Add("## CI")
    if ($ciSystems.Count -gt 0) {
        $lines.Add("Detected in this repository:")
        foreach ($c in $ciSystems) { $lines.Add("- $c") }
    } else {
        $lines.Add("No CI configuration file detected in this repository. Add one and wire the commands above into it before treating any gate as enforced - see ``quality-gates/pipeline-policy.md``.")
    }
    $lines.Add("")

    $lines.Add("## Security and supply chain (not auto-detected - wire deliberately)")
    $lines.Add("- ``trivy fs --scanners vuln,misconfig,secret .``")
    $lines.Add("- ``trivy image <image:tag>``")
    $lines.Add("- ``zap-baseline.py -t <authorized-staging-url>`` (authorized target only)")
    $lines.Add("- SonarQube/SonarCloud scan through the configured CI integration.")
    $lines.Add("- Generate and archive an SBOM with the selected supported tool.")
    $lines.Add("")

    $lines.Add("## Rules")
    $lines.Add("- Pin tool versions in CI where feasible.")
    $lines.Add("- Preserve machine-readable reports as CI artifacts.")
    $lines.Add("- Fail builds on agreed thresholds, not every informational warning.")
    $lines.Add("- Baseline existing legacy findings; prevent new Critical/High findings first.")
    $lines.Add("- Never print secret values in CI logs.")

    Set-Content -Path $cmdsPath -Value $lines
    Write-Host "Generated engineering-framework\quality-gates\commands.md from what was detected in this repository."

    Write-Host "Done. Installed into: $TargetPath"
    Write-Host "Added: .claude\skills\, engineering-framework\ (including an auto-generated quality-gates\commands.md), a pointer block in CLAUDE.md, and a .gitignore block so none of this reaches the remote."
}
finally {
    if (Test-Path $Tmp) {
        Remove-Item -Recurse -Force $Tmp
    }
}
