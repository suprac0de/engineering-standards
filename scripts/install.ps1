<#
.SYNOPSIS
  Install the Engineering Quality & Security Framework into one project.

.EXAMPLE
  ./install.ps1 -TargetPath C:\workspace\MyProject

.NOTES
  Copies everything (policies, checklists, standards, templates, architecture,
  quality-gates, backend-spring, frontend-angular, .claude/skills) into the
  target project. Safe to re-run to update: skills and reference docs are
  always refreshed.

  project\project-profile.yml:
    - Created only if missing.
    - On creation, version fields (java_version, spring_boot_version,
      angular_version, typescript_version) and build_tool/package_manager are
      auto-detected from the target project's pom.xml/build.gradle and
      package.json, when found, and filled in automatically.
    - Business/security fields (business_criticality, data_classification,
      auth_model, sensitive_data, ownership...) can NOT be inferred from code
      and are left as REPLACE_ME for a human to fill in deliberately.
    - Never overwritten on re-run, whether auto-filled or hand-edited.

  CLAUDE.md:
    - ENGINEERING-FRAMEWORK.md (the framework's own CLAUDE.md content) is
      always (re)written in the target project — it is framework-owned.
    - The target project's own CLAUDE.md is created with a short pointer block
      if missing, or gets that same block inserted/updated (between
      <!-- engineering-framework:start/end --> markers) if it already exists —
      the rest of an existing CLAUDE.md is never touched.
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
    $content = $content -replace "$Field`: `"REPLACE_ME`"", "$Field`: `"$Value`""
    Set-Content -Path $ProfilePath -Value $content -NoNewline
}

try {
    if (-not (Test-Path $TargetPath)) {
        throw "Target directory not found: $TargetPath"
    }

    git clone --depth 1 $RepoUrl $Tmp | Out-Null

    New-Item -ItemType Directory -Force -Path (Join-Path $TargetPath ".claude\skills") | Out-Null
    Copy-Item -Path (Join-Path $Tmp ".claude\skills\*") -Destination (Join-Path $TargetPath ".claude\skills") -Recurse -Force

    $dirs = @("policies", "checklists", "standards", "templates", "architecture", "quality-gates", "backend-spring", "frontend-angular")
    foreach ($d in $dirs) {
        New-Item -ItemType Directory -Force -Path (Join-Path $TargetPath $d) | Out-Null
        Copy-Item -Path (Join-Path $Tmp "$d\*") -Destination (Join-Path $TargetPath $d) -Recurse -Force
    }

    # --- project\project-profile.yml -----------------------------------
    New-Item -ItemType Directory -Force -Path (Join-Path $TargetPath "project") | Out-Null
    $profileDest = Join-Path $TargetPath "project\project-profile.yml"

    if (-not (Test-Path $profileDest)) {
        Copy-Item -Path (Join-Path $Tmp "project\project-profile.yml") -Destination $profileDest
        Write-Host "Created project\project-profile.yml."

        $pom = @((Join-Path $TargetPath "pom.xml"), (Join-Path $TargetPath "backend\pom.xml")) | Where-Object { Test-Path $_ } | Select-Object -First 1
        $gradle = @((Join-Path $TargetPath "build.gradle"), (Join-Path $TargetPath "build.gradle.kts"), (Join-Path $TargetPath "backend\build.gradle"), (Join-Path $TargetPath "backend\build.gradle.kts")) | Where-Object { Test-Path $_ } | Select-Object -First 1
        $pkg = @((Join-Path $TargetPath "package.json"), (Join-Path $TargetPath "frontend\package.json")) | Where-Object { Test-Path $_ } | Select-Object -First 1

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
            Write-Host "  Detected Gradle build at $gradle — set build_tool to Gradle. Java/Spring Boot versions were not auto-parsed for Gradle; fill them manually."
        }

        if ($pkg) {
            $pkgContent = Get-Content $pkg -Raw
            $angularVersion = [regex]::Match($pkgContent, '"@angular/core"\s*:\s*"[^\d]*(\d+\.\d+\.\d+)').Groups[1].Value
            $tsVersion = [regex]::Match($pkgContent, '"typescript"\s*:\s*"[^\d]*(\d+\.\d+\.\d+)').Groups[1].Value

            Set-ProfileField $profileDest "angular_version" $angularVersion
            Set-ProfileField $profileDest "typescript_version" $tsVersion

            $pkgDir = Split-Path $pkg -Parent
            if (Test-Path (Join-Path $pkgDir "pnpm-lock.yaml")) {
                $content = Get-Content $profileDest -Raw
                $content = $content -replace 'package_manager: "npm"', 'package_manager: "pnpm"'
                Set-Content -Path $profileDest -Value $content -NoNewline
            } elseif (Test-Path (Join-Path $pkgDir "yarn.lock")) {
                $content = Get-Content $profileDest -Raw
                $content = $content -replace 'package_manager: "npm"', 'package_manager: "yarn"'
                Set-Content -Path $profileDest -Value $content -NoNewline
            }

            if ($angularVersion) { Write-Host "  Detected Angular $angularVersion from $pkg" }
            if ($tsVersion) { Write-Host "  Detected TypeScript $tsVersion from $pkg" }
        }

        Write-Host "Business/security fields (business_criticality, data_classification, auth_model, ownership...) cannot be inferred from code — fill them in by hand before relying on the skills."
    } else {
        Write-Host "project\project-profile.yml already exists — left untouched."
    }

    # --- CLAUDE.md -------------------------------------------------------
    Copy-Item -Path (Join-Path $Tmp "CLAUDE.md") -Destination (Join-Path $TargetPath "ENGINEERING-FRAMEWORK.md") -Force

    $claudeMdDest = Join-Path $TargetPath "CLAUDE.md"
    $block = @"
<!-- engineering-framework:start -->
## Engineering Quality & Security Framework
This project uses the shared engineering framework. Read ``ENGINEERING-FRAMEWORK.md`` for the governance rules (mission, verification, completion report, authority) before non-trivial backend/frontend work. Skills are under ``.claude/skills/``: ``spring-boot-baseline``, ``angular-baseline`` (implementation), ``code-review``, ``security-audit``, ``architecture-review``, ``full-audit``, ``release-readiness``, ``remediate-findings`` (independent review — never self-approved).
<!-- engineering-framework:end -->
"@

    if (-not (Test-Path $claudeMdDest)) {
        Set-Content -Path $claudeMdDest -Value $block
        Write-Host "Created CLAUDE.md with a pointer to ENGINEERING-FRAMEWORK.md."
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

    Write-Host "Done. Installed into: $TargetPath"
}
finally {
    if (Test-Path $Tmp) {
        Remove-Item -Recurse -Force $Tmp
    }
}
