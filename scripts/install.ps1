<#
.SYNOPSIS
  Install the Engineering Quality & Security Framework either into one project,
  or its skills globally for every project on this machine.

.EXAMPLE
  ./install.ps1 -Mode project -TargetPath C:\workspace\MyProject

.EXAMPLE
  ./install.ps1 -Mode global

.NOTES
  Project-level install copies everything (policies, checklists, standards,
  templates, architecture, quality-gates, backend-spring, frontend-angular,
  .claude/skills) into the target project, and only creates
  project/project-profile.yml and CLAUDE.md if they do not already exist
  there (never overwrites a project's own decisions).

  Global install only copies .claude/skills/* into ~/.claude/skills, so the
  skills become available in every project you open with Claude Code. Each
  project still needs its own policies/checklists/project-profile.yml for the
  skills to read (run this script in "project" mode per project too, or copy
  those folders manually).
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("project", "global")]
    [string]$Mode,

    [string]$TargetPath = "."
)

$ErrorActionPreference = "Stop"
$RepoUrl = "https://github.com/suprac0de/engineering-standards.git"
$Tmp = Join-Path $env:TEMP ("engineering-standards-" + [System.Guid]::NewGuid())

try {
    git clone --depth 1 $RepoUrl $Tmp | Out-Null

    if ($Mode -eq "project") {
        if (-not (Test-Path $TargetPath)) {
            throw "Target directory not found: $TargetPath"
        }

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
            Write-Host "CLAUDE.md already exists — left untouched. Merge manually with $Tmp\CLAUDE.md before it is deleted, or re-run and inspect $RepoUrl directly; do not overwrite existing project decisions."
        }

        Write-Host "Done. Installed into: $TargetPath"
    }
    elseif ($Mode -eq "global") {
        $globalSkills = Join-Path $env:USERPROFILE ".claude\skills"
        New-Item -ItemType Directory -Force -Path $globalSkills | Out-Null
        Copy-Item -Path (Join-Path $Tmp ".claude\skills\*") -Destination $globalSkills -Recurse -Force
        Write-Host "Skills installed globally in $globalSkills — available in every project opened with Claude Code."
        Write-Host "Reminder: each project still needs its own policies/checklists/project-profile.yml for the skills to read."
        Write-Host "Run '.\install.ps1 -Mode project -TargetPath <path>' per project for that part, or copy those folders manually."
    }
}
finally {
    if (Test-Path $Tmp) {
        Remove-Item -Recurse -Force $Tmp
    }
}
