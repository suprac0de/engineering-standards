<#
.SYNOPSIS
  Install the Engineering Quality & Security Framework into one project.

.EXAMPLE
  ./install.ps1 -TargetPath C:\workspace\MyProject

.NOTES
  Copies everything (policies, checklists, standards, templates, architecture,
  quality-gates, backend-spring, frontend-angular, .claude/skills) into the
  target project, and only creates project/project-profile.yml and CLAUDE.md
  if they do not already exist there (never overwrites a project's own
  decisions). Safe to re-run to update: skills and reference docs are
  refreshed, project-profile.yml and CLAUDE.md are left untouched if present.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$TargetPath
)

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/suprac0de/engineering-standards.git"
$Tmp = Join-Path $env:TEMP ("engineering-standards-" + [System.Guid]::NewGuid())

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

    New-Item -ItemType Directory -Force -Path (Join-Path $TargetPath "project") | Out-Null
    $profileDest = Join-Path $TargetPath "project\project-profile.yml"
    if (-not (Test-Path $profileDest)) {
        Copy-Item -Path (Join-Path $Tmp "project\project-profile.yml") -Destination $profileDest
        Write-Host "Created project\project-profile.yml — fill it with this project's real versions, data classification and ownership before using the skills."
    } else {
        Write-Host "project\project-profile.yml already exists — left untouched."
    }

    $claudeMdDest = Join-Path $TargetPath "CLAUDE.md"
    if (-not (Test-Path $claudeMdDest)) {
        Copy-Item -Path (Join-Path $Tmp "CLAUDE.md") -Destination $claudeMdDest
        Write-Host "Created CLAUDE.md."
    } else {
        Write-Host "CLAUDE.md already exists — left untouched. Merge manually with $RepoUrl's CLAUDE.md; do not overwrite existing project decisions."
    }

    Write-Host "Done. Installed into: $TargetPath"
}
finally {
    if (Test-Path $Tmp) {
        Remove-Item -Recurse -Force $Tmp
    }
}
