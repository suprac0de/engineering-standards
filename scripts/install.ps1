<#
.SYNOPSIS
  Installateur du framework engineering-standards (Engineering Standards Platform) dans un projet.

.DESCRIPTION
  Implementation parallele de scripts/install.sh : meme comportement, memes fichiers produits, memes codes retour.
  Fichier volontairement en ASCII (accents des fichiers generes encodes en \uXXXX) pour fonctionner avec
  Windows PowerShell 5.1 et PowerShell 7 quel que soit l'encodage de lecture.

  Ajoute au projet cible :
    - .claude\skills\<skill>\          skills Claude Code distribuees (integrations/claude-code/integration.yml)
    - .claude\agents\engineering-framework\, .claude\rules\engineering-framework\
                                       agents et rules a portee de chemin (memes listes)
    - engineering-framework\           Core, packs, profils d'architecture, moteur engstd, integrations
    - engineering-framework\project\   profil (cree s'il manque, jamais ecrase) et framework.lock (version installee)
    - un bloc balise dans CLAUDE.md et dans .gitignore (le reste de ces fichiers n'est jamais modifie)

  Garanties : un fichier du framework modifie localement n'est jamais ecrase ni supprime en silence ; chaque fichier
  remplace est sauvegarde dans engineering-framework\.backups\<horodatage>\ ; en cas d'echec pendant l'ecriture,
  tout est restaure ; la version est verrouillee (framework.lock).

  Codes retour : 0 succes (ou simulation) ; 1 echec avant toute ecriture ; 2 usage ou prerequis ; 3 fichiers
  modifies localement ; 4 politique de version ; 5 echec pendant l'installation, etat restaure ; 6 echec de la
  restauration.

.EXAMPLE
  ./install.ps1 -TargetPath C:\workspace\MonProjet
  ./install.ps1 C:\workspace\MonProjet -DryRun
  ./install.ps1 C:\workspace\MonProjet -Update -AllowMajor -OnModified keep
#>
# Script simple (sans CmdletBinding) : une option inconnue arrive dans $args et donne le code 2, comme install.sh.
param(
    [string]$TargetPath,
    [string]$Version,
    [string]$Ref,
    [string]$Source,
    [switch]$Update,
    [switch]$AllowMajor,
    [switch]$DryRun,
    [string]$Packs,
    [string]$OnModified = 'abort',
    [switch]$TrackProjectConfig,
    [string]$ExpectedCommit,
    [switch]$Help
)

$ErrorActionPreference = 'Stop'
$InstallerVersion = '2.1.4'
$RepoUrl = 'https://github.com/suprac0de/engineering-standards.git'
$StartMark = '<!-- engineering-framework:start -->'
$EndMark = '<!-- engineering-framework:end -->'
$GitStart = '# engineering-framework:start'
$GitEnd = '# engineering-framework:end'
$Sep = [System.IO.Path]::DirectorySeparatorChar
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$Latin1 = [System.Text.Encoding]::GetEncoding(28591)
$Sha = [System.Security.Cryptography.SHA256]::Create()
$script:Tmp = $null

# Texte avec sequences \uXXXX -> caracteres accentues (les fichiers generes sont identiques a ceux de install.sh).
function T([string]$s) { return [regex]::Unescape($s) }
function Say([string]$m) { Write-Host $m }
function Warn([string]$m) { [Console]::Error.WriteLine("Attention : $m") }
function Remove-Tmp {
    if ($script:Tmp -and (Test-Path -LiteralPath $script:Tmp)) {
        Remove-Item -LiteralPath $script:Tmp -Recurse -Force -ErrorAction SilentlyContinue
    }
}
function Die([int]$code, [string]$m) {
    [Console]::Error.WriteLine("Erreur : $m")
    Remove-Tmp
    exit $code
}

function Show-Usage {
    @"
Installateur engineering-standards $InstallerVersion

Usage : install.ps1 [-TargetPath] <dossier-du-projet> [options]

Version installee
  -Version X.Y.Z        installer cette version publiee (tag vX.Y.Z) ; autorise un changement de version majeure
  -Ref <branche|tag>    installer une reference git non publiee (tests, preversions)
  -Source <dossier>     installer depuis une copie locale du depot engineering-standards
  -Update               passer a la derniere version publiee (sinon : version verrouillee dans framework.lock)
  -AllowMajor           autoriser le passage a une version majeure superieure (ex. 1.x vers 2.x)
  -ExpectedCommit SHA   refuser l'installation si le commit obtenu n'est pas celui-ci

Contenu
  -Packs <liste>        packs technologiques separes par des virgules (ex. java/spring-boot) ou all
  -TrackProjectConfig   versionner engineering-framework/project/ dans git (necessaire pour la CI)

Securite
  -DryRun               afficher ce qui serait fait, sans rien modifier
  -OnModified <mode>    fichiers du framework modifies localement : abort (defaut), keep, overwrite
  -Help                 afficher cette aide

Codes retour : 0 succes ; 1 echec avant ecriture ; 2 usage ou prerequis ; 3 fichiers modifies localement ;
4 politique de version ; 5 echec, etat restaure ; 6 echec de la restauration.
"@ | Write-Host
}

if ($Help) { Show-Usage; exit 0 }
if ($args.Count -gt 0) { Die 2 ("argument ou option inattendu : " + ($args -join ' ') + ' (voir -Help)') }

# --- Validation des entrees ------------------------------------------------------------------------------------
# Miroir du depot (option prise en charge, utilisee par les modeles de CI et les tests) : https:// ou file:// seulement.
# La source utilisee est toujours affichee et enregistree dans le verrou ; -ExpectedCommit en verifie l'integrite.
if ($env:ENGSTD_INSTALL_REPO_URL) {
    if ($env:ENGSTD_INSTALL_REPO_URL -cmatch '^(https|file)://') { $RepoUrl = $env:ENGSTD_INSTALL_REPO_URL }
    else { Die 2 'ENGSTD_INSTALL_REPO_URL doit commencer par https:// ou file://' }
}
foreach ($pair in @(@('TargetPath', $TargetPath), @('Version', $Version), @('Ref', $Ref), @('Source', $Source),
        @('Packs', $Packs), @('ExpectedCommit', $ExpectedCommit), @('OnModified', $OnModified))) {
    if ($pair[1] -and ($pair[1].Contains("`n") -or $pair[1].Contains("`r"))) { Die 2 ("valeur invalide (retour a la ligne) pour -" + $pair[0]) }
}
if (-not $TargetPath) { Show-Usage; Die 2 'dossier du projet manquant' }
if (-not (Test-Path -LiteralPath $TargetPath -PathType Container)) { Die 2 "dossier introuvable : $TargetPath" }
$Target = (Resolve-Path -LiteralPath $TargetPath).ProviderPath.TrimEnd('\', '/')
if (-not $Target -or [System.IO.Path]::GetPathRoot($Target + $Sep) -eq ($Target + $Sep)) {
    Die 2 "refus d'installer a la racine d'un volume"
}

if ($Version) { $Version = $Version -creplace '^v', '' }
if ($Version) {
    if ($Version -cnotmatch '^[0-9]+\.[0-9]+\.[0-9]+$') { Die 2 "-Version attend X.Y.Z (recu : $Version)" }
    if ([int]($Version.Split('.')[0]) -lt 2) { Die 2 "les versions 1.x s'installent avec l'installateur 1.x (tag v$Version)" }
}
if ($Ref) {
    if ($Ref -cnotmatch '^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$' -or $Ref.Contains('..')) { Die 2 "-Ref invalide : $Ref" }
}
$exclusive = @(@($Version, $Ref, $Source) | Where-Object { $_ })
if ($exclusive.Count -gt 1) { Die 2 '-Version, -Ref et -Source s''excluent mutuellement' }
if (@('abort', 'keep', 'overwrite') -notcontains $OnModified) {
    Die 2 "-OnModified attend abort, keep ou overwrite (recu : $OnModified)"
}
$OnModified = $OnModified.ToLowerInvariant()
if ($ExpectedCommit -and $ExpectedCommit -cnotmatch '^[0-9a-f]{7,40}$') {
    Die 2 '-ExpectedCommit attend un identifiant de commit hexadecimal'
}
if ($Packs -and $Packs -cne 'all' -and $Packs -cnotmatch '^[a-z0-9-]+/[a-z0-9-]+(,[a-z0-9-]+/[a-z0-9-]+)*$') {
    Die 2 "-Packs attend all ou une liste langage/pack separee par des virgules (recu : $Packs)"
}

# --- Prerequis -------------------------------------------------------------------------------------------------
$psv = $PSVersionTable.PSVersion
if ($psv.Major -lt 5 -or ($psv.Major -eq 5 -and $psv.Minor -lt 1)) { Die 2 "PowerShell 5.1 ou plus recent est requis ($psv)" }
$HasGit = [bool](Get-Command git -ErrorAction SilentlyContinue)
if (-not $Source -and -not $HasGit) { Die 2 'git est requis pour telecharger le framework (ou utiliser -Source)' }

function Invoke-Git([string[]]$GitArgs) {
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $output = & git @GitArgs 2>$null
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previous
    }
    return @{ Code = $code; Out = @($output) }
}

# Empreinte SHA-256 d'un fichier, retours chariot retires (un fichier converti en CRLF reste reconnu).
function Get-NormHash([string]$path) {
    $bytes = [System.IO.File]::ReadAllBytes($path)
    if ([Array]::IndexOf($bytes, [byte]13) -ge 0) {
        $bytes = $Latin1.GetBytes($Latin1.GetString($bytes).Replace("`r", ''))
    }
    return ([System.BitConverter]::ToString($Sha.ComputeHash($bytes)) -creplace '-', '').ToLowerInvariant()
}
function Join-Rel([string]$root, [string]$rel) { return [System.IO.Path]::Combine($root, $rel.Replace('/', $Sep)) }
function Test-Link([string]$path) {
    # Get-Item plutot que Test-Path : un lien casse est aussi un lien (comme [ -L ] dans install.sh).
    $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    if (-not $item) { return $false }
    return (@('SymbolicLink', 'Junction') -contains [string]$item.LinkType)
}
# Tables sensibles a la casse (les chemins et empreintes se comparent octet par octet, comme dans install.sh).
function New-OrdinalTable { return New-Object System.Collections.Hashtable ([StringComparer]::Ordinal) }
function Write-Text([string]$path, [string]$text) { [System.IO.File]::WriteAllText($path, $text, $Utf8NoBom) }
function Read-Lines([string]$path) {
    # Lignes d'un fichier texte, sans le saut de ligne final (les CR eventuels restent dans chaque ligne).
    $text = [System.IO.File]::ReadAllText($path)
    if ($text.Length -eq 0) { return @() }
    if ($text.EndsWith("`n")) { $text = $text.Substring(0, $text.Length - 1) }
    return @($text.Split("`n"))
}
function Compare-Version([string]$a, [string]$b) {
    $x = $a.Split('.') | ForEach-Object { [int]$_ }
    $y = $b.Split('.') | ForEach-Object { [int]$_ }
    for ($i = 0; $i -lt 3; $i++) {
        if ($x[$i] -lt $y[$i]) { return -1 }
        if ($x[$i] -gt $y[$i]) { return 1 }
    }
    return 0
}
function Sort-Ordinal([string[]]$items) {
    $array = [string[]]@($items | Select-Object -Unique)
    [Array]::Sort($array, [StringComparer]::Ordinal)
    return , $array
}

$script:Tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('engstd-install-' + [System.Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $script:Tmp | Out-Null

try {
# --- Etat du projet cible --------------------------------------------------------------------------------------
$FW = Join-Path $Target 'engineering-framework'
$LockPath = Join-Rel $Target 'engineering-framework/project/framework.lock'
$ManifestPath = Join-Rel $Target 'engineering-framework/.install-manifest'
$AgentsRel = '.claude/agents/engineering-framework'
$RulesRel = '.claude/rules/engineering-framework'
foreach ($rel in @('engineering-framework', 'engineering-framework/project', '.claude', '.claude/skills', '.claude/agents', $AgentsRel,
        '.claude/rules', $RulesRel)) {
    if (Test-Link (Join-Rel $Target $rel)) { Die 2 "$rel est un lien symbolique : refus d'ecrire au travers (le remplacer par un dossier)" }
}
if ((Test-Path -LiteralPath $FW) -and -not (Test-Path -LiteralPath $FW -PathType Container)) {
    Die 2 "engineering-framework existe dans le projet mais n'est pas un dossier"
}

$Lock = @{}
if (Test-Path -LiteralPath $LockPath -PathType Leaf) {
    foreach ($line in Read-Lines $LockPath) {
        $m = [regex]::Match($line.TrimEnd("`r"), '^([a-z_]+):\s*"?([^"]*)"?\s*$')
        if ($m.Success -and -not $Lock.ContainsKey($m.Groups[1].Value)) { $Lock[$m.Groups[1].Value] = $m.Groups[2].Value }
    }
    if ([string]$Lock['version'] -cnotmatch '^[0-9]+\.[0-9]+\.[0-9]+$') { Die 2 ("framework.lock illisible (version : " + $Lock['version'] + ')') }
    if ($Lock['ref'] -and $Lock['ref'] -cnotmatch '^[A-Za-z0-9][A-Za-z0-9._/-]{0,99}$') { Die 2 'framework.lock : ref invalide' }
    if ($Lock['commit'] -and $Lock['commit'] -ne 'inconnu' -and $Lock['commit'] -cnotmatch '^[0-9a-f]{7,40}$') { Die 2 'framework.lock : commit invalide' }
    if ($Lock['packs'] -and $Lock['packs'] -ne 'all' -and $Lock['packs'] -cnotmatch '^[a-z0-9-]+/[a-z0-9-]+(,[a-z0-9-]+/[a-z0-9-]+)*$') { Die 2 'framework.lock : packs invalides' }
}
$LockVersion = [string]$Lock['version']

$Legacy = $false
if (-not (Test-Path -LiteralPath $ManifestPath) -and -not (Test-Path -LiteralPath $LockPath)) {
    foreach ($d in @('policies', 'checklists', 'standards', 'templates', 'architecture', 'quality-gates', 'backend-spring', 'frontend-angular', 'audits')) {
        if (Test-Path -LiteralPath (Join-Path $FW $d) -PathType Container) { $Legacy = $true }
    }
    if (Test-Path -LiteralPath (Join-Path $FW 'CLAUDE.md') -PathType Leaf) { $Legacy = $true }
}
$FlatLegacy = (Test-Path -LiteralPath (Join-Path $Target 'ENGINEERING-FRAMEWORK.md')) -or
    ((Test-Path -LiteralPath (Join-Rel $Target 'policies/security-policy.md')) -and (Test-Path -LiteralPath (Join-Rel $Target 'checklists/production.md')))
if ($LockVersion) { $Installed = $LockVersion } elseif ($Legacy) { $Installed = '1.x' } else { $Installed = '' }

# --- Obtention du framework ------------------------------------------------------------------------------------
$Kind = ''
$RefName = ''
if ($Source) {
    if (-not (Test-Path -LiteralPath $Source -PathType Container)) { Die 2 "-Source : dossier introuvable : $Source" }
    $Src = (Resolve-Path -LiteralPath $Source).ProviderPath.TrimEnd('\', '/')
    if ($Src -eq $Target) { Die 2 '-Source et le projet cible sont le meme dossier' }
    $Kind = 'source'
    $RefName = 'local'
    $SrcCommit = 'inconnu'
    if ($HasGit) {
        $r = Invoke-Git @('-C', $Src, 'rev-parse', 'HEAD')
        if ($r.Code -eq 0 -and [string]$r.Out[0] -cmatch '^[0-9a-f]{40}$') { $SrcCommit = [string]$r.Out[0] }
    }
    $SrcOrigin = 'local'
} else {
    if ($Version) { $Kind = 'explicit'; $RefName = "v$Version" }
    elseif ($Ref) { $Kind = 'ref'; $RefName = $Ref }
    elseif ($LockVersion -and -not $Update) {
        $Kind = 'locked'
        $RefName = if ($Lock['ref']) { [string]$Lock['ref'] } else { "v$LockVersion" }
        if ($RefName -eq 'local') { Die 2 'la version verrouillee a ete installee depuis une copie locale : preciser -Source, -Version ou -Update' }
    } else {
        $r = Invoke-Git @('ls-remote', '--tags', '--refs', $RepoUrl, 'v*')
        $latest = $null
        if ($r.Code -eq 0) {
            $versions = @($r.Out | ForEach-Object { ([string]$_ -split "`t")[-1] -creplace '^refs/tags/v', '' } |
                Where-Object { $_ -cmatch '^[0-9]+\.[0-9]+\.[0-9]+$' })
            foreach ($v in $versions) { if (-not $latest -or (Compare-Version $v $latest) -gt 0) { $latest = $v } }
        }
        if ($latest) { $Kind = 'latest'; $RefName = "v$latest" }
        else {
            $h = Invoke-Git @('ls-remote', '--heads', $RepoUrl, 'main')
            if ($h.Code -ne 0) { Die 1 "depot injoignable : $RepoUrl" }
            $Kind = 'unreleased'
            $RefName = 'main'
            Warn 'aucune version publiee (tag vX.Y.Z) : installation de la branche main, non reproductible'
        }
    }
    Say "Telechargement de $RepoUrl ($RefName)..."
    $Src = Join-Path $script:Tmp 'src'
    $r = Invoke-Git @('-c', 'advice.detachedHead=false', 'clone', '--quiet', '--depth', '1', '--branch', $RefName, '--', $RepoUrl, $Src)
    if ($r.Code -ne 0) { Die 1 "telechargement impossible ($RefName) depuis $RepoUrl" }
    $r = Invoke-Git @('-C', $Src, 'rev-parse', 'HEAD')
    if ($r.Code -ne 0) { Die 1 'commit telecharge illisible' }
    $SrcCommit = [string]$r.Out[0]
    $SrcOrigin = $RepoUrl
}

# --- Integrite de la source ------------------------------------------------------------------------------------
$versionFile = Join-Path $Src 'VERSION'
if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf)) { Die 1 "source invalide : fichier VERSION absent ($Src)" }
$SrcVersion = ([System.IO.File]::ReadAllText($versionFile)) -creplace '[\s]', ''
if ($SrcVersion -cnotmatch '^[0-9]+\.[0-9]+\.[0-9]+$') { Die 1 "source invalide : VERSION $SrcVersion" }
foreach ($required in @('engineering-framework/tools/engstd.py', 'engineering-framework/integrations/claude-code/integration.yml',
        'engineering-framework/integrations/claude-code/claude-md-block.md', 'engineering-framework/project/project-profile.yml')) {
    if (-not (Test-Path -LiteralPath (Join-Rel $Src $required) -PathType Leaf)) {
        Die 1 "source invalide ou version non prise en charge par cet installateur : $required absent"
    }
}
if ($RefName -cmatch '^v[0-9]' -and $RefName -ne "v$SrcVersion") { Die 1 "incoherence : le tag $RefName contient la version $SrcVersion" }
if ($ExpectedCommit -and -not $SrcCommit.StartsWith($ExpectedCommit)) {
    Die 1 "commit obtenu ($SrcCommit) different du commit attendu ($ExpectedCommit)"
}
if ($Kind -eq 'locked' -and $Lock['commit'] -and $Lock['commit'] -ne 'inconnu' -and $RefName -cmatch '^v[0-9]' -and $SrcCommit -ne $Lock['commit']) {
    Die 1 ("le tag $RefName pointe vers $SrcCommit alors que le verrou indique " + $Lock['commit'] + ' : tag deplace, installation refusee')
}
foreach ($dir in @('engineering-framework', '.claude/skills', $AgentsRel, $RulesRel)) {
    $links = @(Get-ChildItem -LiteralPath (Join-Rel $Src $dir) -Recurse -Force -ErrorAction SilentlyContinue |
        Where-Object { @('SymbolicLink', 'Junction') -contains [string]$_.LinkType })
    if ($links.Count -gt 0) { Die 1 'la source contient des liens symboliques : installation refusee' }
}

# --- Politique de version --------------------------------------------------------------------------------------
if ((Compare-Version $InstallerVersion $SrcVersion) -lt 0) {
    Warn "cet installateur ($InstallerVersion) est plus ancien que la version a installer ($SrcVersion) : il peut en ignorer des fichiers ; le retelecharger, puis relancer"
}
$Transition = 'installation initiale'
if ($Installed) {
    if ($Installed -eq '1.x') { $installedMajor = 1; $cmp = 1 }
    else { $installedMajor = [int]$Installed.Split('.')[0]; $cmp = Compare-Version $SrcVersion $Installed }
    $srcMajor = [int]$SrcVersion.Split('.')[0]
    if ($cmp -eq 0) { $Transition = "r$(T '\u00e9')installation de $Installed" }
    elseif ($cmp -gt 0) { $Transition = "mise $(T '\u00e0') jour $Installed -> $SrcVersion" }
    else { $Transition = "retour arri$(T '\u00e8')re $Installed -> $SrcVersion" }
    if ($Kind -ne 'explicit') {
        if ($cmp -ne 0 -and $LockVersion -and -not $Update) {
            Die 4 "version verrouillee $LockVersion, source $SrcVersion : ajouter -Update pour changer de version"
        }
        if ($cmp -eq -1) { Die 4 "retour arriere $Installed -> $SrcVersion refuse : le demander explicitement avec -Version $SrcVersion" }
        if ($srcMajor -gt $installedMajor -and -not $AllowMajor) {
            Die 4 "passage a une version majeure ($Installed -> $SrcVersion) : relire docs/getting-started/migration-1.x-to-2.0.md, simuler avec -DryRun, puis relancer avec -AllowMajor"
        }
    }
    if ($cmp -eq -1) { Warn "retour arriere demande explicitement : $Installed -> $SrcVersion" }
}

# --- Skills et packs -------------------------------------------------------------------------------------------
function Get-YamlList([string]$path, [string]$key) {
    $inList = $false
    $values = @()
    foreach ($raw in Read-Lines $path) {
        $line = $raw.TrimEnd("`r")
        if ($line -cmatch '^[A-Za-z_]+:') { $inList = $line.StartsWith("${key}:") }
        elseif ($inList -and $line.StartsWith('  - ')) { $values += $line.Substring(4) }
    }
    return , $values
}
$Skills = Get-YamlList (Join-Rel $Src 'engineering-framework/integrations/claude-code/integration.yml') 'skills'
if ($Skills.Count -eq 0) { Die 1 'integration.yml : aucune skill declaree' }
foreach ($skill in $Skills) {
    if ($skill -cnotmatch '^[a-z0-9][a-z0-9-]*$') { Die 1 "integration.yml : identifiant de skill invalide : $skill" }
    if (-not (Test-Path -LiteralPath (Join-Rel $Src ".claude/skills/$skill/SKILL.md") -PathType Leaf)) { Die 1 "skill declaree mais absente de la source : $skill" }
}
# Agents et rules : listes facultatives (absentes des versions anterieures a 2.1).
$Agents = Get-YamlList (Join-Rel $Src 'engineering-framework/integrations/claude-code/integration.yml') 'agents'
foreach ($agent in $Agents) {
    if ($agent -cnotmatch '^[a-z0-9][a-z0-9-]*$') { Die 1 "integration.yml : identifiant d'agent invalide : $agent" }
    if (-not (Test-Path -LiteralPath (Join-Rel $Src "$AgentsRel/$agent.md") -PathType Leaf)) { Die 1 "agent declare mais absent de la source : $agent" }
}
$Rules = Get-YamlList (Join-Rel $Src 'engineering-framework/integrations/claude-code/integration.yml') 'rules'
foreach ($rule in $Rules) {
    if ($rule -cnotmatch '^[a-z0-9][a-z0-9-]*$') { Die 1 "integration.yml : identifiant de rule invalide : $rule" }
    if (-not (Test-Path -LiteralPath (Join-Rel $Src "$RulesRel/$rule.md") -PathType Leaf)) { Die 1 "rule declaree mais absente de la source : $rule" }
}

$packsRoot = Join-Rel $Src 'engineering-framework/technology-packs'
$AvailablePacks = @()
foreach ($lang in @(Get-ChildItem -LiteralPath $packsRoot -Directory -Force)) {
    foreach ($pack in @(Get-ChildItem -LiteralPath $lang.FullName -Directory -Force)) {
        if (Test-Path -LiteralPath (Join-Path $pack.FullName 'pack.yml') -PathType Leaf) { $AvailablePacks += ($lang.Name + '/' + $pack.Name) }
    }
}
$AvailablePacks = Sort-Ordinal $AvailablePacks
$PacksValue = if ($Packs) { $Packs } elseif ($Lock['packs']) { [string]$Lock['packs'] } else { 'all' }
if ($PacksValue -eq 'all') { $SelectedPacks = $AvailablePacks }
else {
    $SelectedPacks = Sort-Ordinal ($PacksValue.Split(','))
    foreach ($pack in $SelectedPacks) {
        if ($AvailablePacks -notcontains $pack) { Die 2 ("pack inconnu : $pack (disponibles : " + ($AvailablePacks -join ' ') + ')') }
        $manifestText = [System.IO.File]::ReadAllText((Join-Rel $Src "engineering-framework/technology-packs/$pack/pack.yml"))
        if ($manifestText -cmatch '(?m)^status:\s*planned') { Warn "le pack $pack est planifie : il est declare mais non fonctionnel" }
    }
    $PacksValue = $SelectedPacks -join ','
}
$Track = [bool]$TrackProjectConfig -or ($Lock['track_project_config'] -eq 'true')

# --- Liste des fichiers a installer ----------------------------------------------------------------------------
function Get-RelFiles([string]$root, [string]$sub) {
    # .NET plutot que Get-ChildItem : les chemins renvoyes commencent exactement par $base (pas de nom court 8.3
    # ni de chemin reecrit), fichiers caches compris. La source a deja ete verifiee sans lien symbolique.
    $base = Join-Rel $root $sub
    if (-not (Test-Path -LiteralPath $base -PathType Container)) { return @() }
    return @([System.IO.Directory]::GetFiles($base, '*', [System.IO.SearchOption]::AllDirectories) | ForEach-Object {
            $sub + '/' + $_.Substring($base.Length).TrimStart('\', '/').Replace('\', '/') })
}
$rawFiles = @(Get-RelFiles $Src 'engineering-framework' | Where-Object {
        $_ -cnotmatch '^engineering-framework/project/' -and $_ -cnotmatch '/__pycache__/' -and $_ -cnotmatch '\.pyc$' -and
        $_ -cnotmatch '^engineering-framework/\.backups/' -and $_ -cnotmatch '(^|/)(\.install-manifest|\.DS_Store|VERSION)$' -and
        $_ -ne 'engineering-framework/quality-gates/commands.md' })
foreach ($pack in $AvailablePacks) {
    if ($SelectedPacks -notcontains $pack) {
        $prefixPack = "engineering-framework/technology-packs/$pack/"
        $rawFiles = @($rawFiles | Where-Object { -not $_.StartsWith($prefixPack) })
    }
}
foreach ($skill in $Skills) {
    $rawFiles += @(Get-RelFiles $Src ".claude/skills/$skill" | Where-Object { $_ -cnotmatch '(^|/)\.DS_Store$' })
}
foreach ($agent in $Agents) { $rawFiles += "$AgentsRel/$agent.md" }
foreach ($rule in $Rules) { $rawFiles += "$RulesRel/$rule.md" }
$rawFiles += 'engineering-framework/VERSION'
$Files = Sort-Ordinal $rawFiles
function Test-ValidRel([string]$rel) {
    return ($rel -cmatch '^(engineering-framework|\.claude/skills|\.claude/(agents|rules)/engineering-framework)/[A-Za-z0-9._@+/-]+$') -and -not $rel.Contains('..') -and
        -not $rel.Contains('//') -and -not $rel.StartsWith('engineering-framework/project/')
}
foreach ($rel in $Files) { if (-not (Test-ValidRel $rel)) { Die 1 "nom de fichier inattendu dans la source : $rel" } }
function Get-SrcPath([string]$rel) {
    if ($rel -eq 'engineering-framework/VERSION') { return $versionFile }
    return Join-Rel $Src $rel
}

$NewHash = New-OrdinalTable
foreach ($rel in $Files) { $NewHash[$rel] = Get-NormHash (Get-SrcPath $rel) }

# Empreintes de reference : manifeste, sinon empreintes historiques 1.x.
$Known = New-OrdinalTable
$KnownFirst = New-OrdinalTable
$knownSource = $null
if (Test-Path -LiteralPath $ManifestPath -PathType Leaf) { $knownSource = $ManifestPath }
else {
    # Aussi sans engineering-framework/ : des skills 1.x peuvent etre restees seules dans le projet.
    $knownSource = Join-Rel $Src 'scripts/legacy-checksums.txt'
    if (-not (Test-Path -LiteralPath $knownSource -PathType Leaf)) {
        if ($Legacy) { Die 1 'source sans scripts/legacy-checksums.txt : mise a jour 1.x impossible' }
        $knownSource = $null
    }
}
if ($knownSource) {
    foreach ($raw in Read-Lines $knownSource) {
        $line = $raw.TrimEnd("`r")
        if ($line -cmatch '^[0-9a-f]{64}  ') {
            $Known[$line] = $true
            $r = $line.Substring(66)
            if (-not $KnownFirst.ContainsKey($r)) { $KnownFirst[$r] = $line }
        }
    }
}

$fileSet = New-OrdinalTable
foreach ($rel in $Files) { $fileSet[$rel] = $true }
$Previous = @()
foreach ($r in (Sort-Ordinal @($KnownFirst.Keys))) {
    if ($fileSet.ContainsKey($r)) { continue }
    if (-not (Test-ValidRel $r)) { Warn "entree ignoree dans le manifeste : $r"; continue }
    $Previous += $r
}

function Get-State([string]$rel) {
    $path = Join-Rel $Target $rel
    if (Test-Link $path) { return 'link' }
    if (Test-Path -LiteralPath $path -PathType Container) { return 'dir' }
    if (Test-Path -LiteralPath $path -PathType Leaf) { return 'file' }
    return 'missing'
}
$Plan = @{ add = @(); update = @(); same = @(); conflict = @(); blocked = @(); delete = @(); 'conflict-delete' = @() }
foreach ($rel in $Files) {
    $state = Get-State $rel
    if ($state -eq 'link') { $Plan.conflict += $rel; continue }
    if ($state -eq 'dir') { $Plan.blocked += $rel; continue }
    if ($state -eq 'missing') { $Plan.add += $rel; continue }
    $current = Get-NormHash (Join-Rel $Target $rel)
    if ($current -eq $NewHash[$rel]) { $Plan.same += $rel }
    elseif ($Known.ContainsKey("$current  $rel")) { $Plan.update += $rel }
    else { $Plan.conflict += $rel }
}
foreach ($rel in $Previous) {
    $state = Get-State $rel
    if ($state -eq 'missing') { continue }
    if ($state -eq 'file' -and $Known.ContainsKey((Get-NormHash (Join-Rel $Target $rel)) + "  $rel")) { $Plan.delete += $rel }
    else { $Plan['conflict-delete'] += $rel }
}
$NConflict = $Plan.conflict.Count + $Plan['conflict-delete'].Count

# --- Detection de l'outillage du projet (profil et commands.md) ------------------------------------------------
function First-Existing([string[]]$rels) {
    foreach ($rel in $rels) { if (Test-Path -LiteralPath (Join-Rel $Target $rel) -PathType Leaf) { return $rel } }
    return $null
}
$PomRel = First-Existing @('pom.xml', 'backend/pom.xml')
$GradleRel = First-Existing @('build.gradle', 'build.gradle.kts', 'backend/build.gradle', 'backend/build.gradle.kts')
$PkgRel = First-Existing @('package.json', 'frontend/package.json')
function Read-TargetText([string]$rel) {
    if (-not $rel) { return '' }
    return [System.IO.File]::ReadAllText((Join-Rel $Target $rel))
}
$PomText = Read-TargetText $PomRel
$GradleText = Read-TargetText $GradleRel
$PkgText = Read-TargetText $PkgRel
$PackageManager = ''
$PkgDirRel = ''
if ($PkgRel) {
    $PkgDirRel = if ($PkgRel.Contains('/')) { $PkgRel.Substring(0, $PkgRel.LastIndexOf('/')) } else { '' }
    $pkgDir = if ($PkgDirRel) { Join-Rel $Target $PkgDirRel } else { $Target }
    $PackageManager = 'npm'
    if (Test-Path -LiteralPath (Join-Path $pkgDir 'yarn.lock')) { $PackageManager = 'yarn' }
    if (Test-Path -LiteralPath (Join-Path $pkgDir 'pnpm-lock.yaml')) { $PackageManager = 'pnpm' }
}
$CiList = @()
$workflows = Join-Rel $Target '.github/workflows'
if (Test-Path -LiteralPath $workflows -PathType Container) {
    $wf = @(Get-ChildItem -LiteralPath $workflows -File -Force | Where-Object { $_.Name -cmatch '\.(yml|yaml)$' })
    if ($wf.Count -gt 0) { $CiList += 'GitHub Actions (.github/workflows/)' }
}
if (Test-Path -LiteralPath (Join-Path $Target '.gitlab-ci.yml') -PathType Leaf) { $CiList += 'GitLab CI (.gitlab-ci.yml)' }
if (Test-Path -LiteralPath (Join-Path $Target 'Jenkinsfile') -PathType Leaf) { $CiList += 'Jenkins (Jenkinsfile)' }
if (Test-Path -LiteralPath (Join-Path $Target 'azure-pipelines.yml') -PathType Leaf) { $CiList += 'Azure Pipelines (azure-pipelines.yml)' }
if (Test-Path -LiteralPath (Join-Rel $Target '.circleci/config.yml') -PathType Leaf) { $CiList += 'CircleCI (.circleci/config.yml)' }
if (Test-Path -LiteralPath (Join-Path $Target 'bitbucket-pipelines.yml') -PathType Leaf) { $CiList += 'Bitbucket Pipelines (bitbucket-pipelines.yml)' }

function First-Match([string]$text, [string]$pattern, [int]$group) {
    $m = [regex]::Match($text, $pattern)
    if ($m.Success) { return $m.Groups[$group].Value }
    return ''
}
$JavaVersion = ''
$SpringBootVersion = ''
$BuildTool = ''
if ($PomRel) {
    $BuildTool = 'Maven'
    $JavaVersion = First-Match $PomText '<java\.version>([^<]+)' 1
    if (-not $JavaVersion) { $JavaVersion = First-Match $PomText '<maven\.compiler\.release>([^<]+)' 1 }
    $pomLines = @($PomText -split "`n")
    for ($i = 0; $i -lt $pomLines.Count -and -not $SpringBootVersion; $i++) {
        if ($pomLines[$i].Contains('spring-boot-starter-parent')) {
            $last = [Math]::Min($i + 5, $pomLines.Count - 1)
            for ($j = $i; $j -le $last -and -not $SpringBootVersion; $j++) {
                $SpringBootVersion = First-Match $pomLines[$j] '<version>([^<]+)' 1
            }
        }
    }
} elseif ($GradleRel) {
    $BuildTool = 'Gradle'
    $JavaVersion = First-Match $GradleText 'JavaLanguageVersion\.of\(([0-9]+)\)' 1
    if (-not $JavaVersion) { $JavaVersion = (First-Match $GradleText 'sourceCompatibility[^0-9]*([0-9][0-9_.]*)' 1).Replace('_', '.') }
    $SpringBootVersion = First-Match $GradleText 'org\.springframework\.boot[''"]\)?[ \t]+version[ \t]+[''"]([0-9][^''"]*)' 1
}
$AngularVersion = ''
$TsVersion = ''
if ($PkgRel) {
    $AngularVersion = First-Match (First-Match $PkgText '"@angular/core"\s*:\s*"[^"]+"' 0) '[0-9]+\.[0-9]+\.[0-9]+' 0
    $TsVersion = First-Match (First-Match $PkgText '"typescript"\s*:\s*"[^"]+"' 0) '[0-9]+\.[0-9]+\.[0-9]+' 0
}
foreach ($v in @($JavaVersion, $SpringBootVersion, $AngularVersion, $TsVersion)) {
    if ($v -and $v -cnotmatch '^[0-9A-Za-z._-]{1,40}$') { Die 1 "valeur detectee inattendue : $v" }
}

# --- Blocs CLAUDE.md et .gitignore -----------------------------------------------------------------------------
$BlockFile = Join-Rel $Src 'engineering-framework/integrations/claude-code/claude-md-block.md'
$blockLines = @(Read-Lines $BlockFile)
if ($blockLines.Count -eq 0 -or $blockLines[0].TrimEnd("`r") -cne $StartMark) { Die 1 'claude-md-block.md : marqueur de debut absent' }
if ($blockLines[-1].TrimEnd("`r") -cne $EndMark) { Die 1 'claude-md-block.md : marqueur de fin absent' }
# Blocs manipules en Latin-1 (un caractere par octet) : CLAUDE.md et .gitignore gardent leurs octets d'origine.
$ClaudeBlock = [System.IO.File]::ReadAllText($BlockFile, $Latin1)
$gitLines = @($GitStart,
    (T '# Engineering Standards Platform : outillage local et rapports g\u00e9n\u00e9r\u00e9s, hors du d\u00e9p\u00f4t distant.'),
    (T '# Bloc g\u00e9r\u00e9 par l''installateur (remplac\u00e9 \u00e0 chaque installation) ; le reste du fichier n''est pas modifi\u00e9.'))
foreach ($skill in $Skills) { $gitLines += ".claude/skills/$skill/" }
if ($Agents.Count -gt 0) { $gitLines += "$AgentsRel/" }
if ($Rules.Count -gt 0) { $gitLines += "$RulesRel/" }
$gitLines += '.claude/settings.local.json'
$gitLines += 'engineering-framework/*'
if ($Track) {
    $gitLines += (T '# Configuration du projet versionn\u00e9e : profil, exceptions, verrou.')
    $gitLines += '!engineering-framework/project/'
}
$gitLines += 'audits/'
$gitLines += $GitEnd
$GitBlock = $Latin1.GetString($Utf8NoBom.GetBytes(($gitLines -join "`n") + "`n"))

function Get-MarkerState([string]$path, [string]$start, [string]$end) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { return 'none' }
    $ns = 0; $ne = 0; $bad = $false
    foreach ($raw in Read-Lines $path) {
        $l = $raw.TrimEnd([char[]]" `t`r")
        if ($l -ceq $start) { $ns++; if ($ne -gt 0) { $bad = $true } }
        if ($l -ceq $end) { $ne++; if ($ns -eq 0) { $bad = $true } }
    }
    if ($ns -eq 0 -and $ne -eq 0) { return 'none' }
    if ($ns -eq 1 -and $ne -eq 1 -and -not $bad) { return 'ok' }
    return 'invalid'
}
function Get-BlockAction([string]$path, [string]$start, [string]$end) {
    if (Test-Link $path) { return 'symlink' }
    if (-not (Test-Path -LiteralPath $path)) { return 'create' }
    switch (Get-MarkerState $path $start $end) {
        'none' { return 'append' }
        'ok' { return 'replace' }
        default { return 'invalid' }
    }
}
$ClaudeAction = Get-BlockAction (Join-Path $Target 'CLAUDE.md') $StartMark $EndMark
$GitignoreAction = Get-BlockAction (Join-Path $Target '.gitignore') $GitStart $GitEnd
if ($ClaudeAction -eq 'invalid') { Die 2 'CLAUDE.md : marqueurs engineering-framework incomplets ou dupliques, a corriger a la main' }
if ($GitignoreAction -eq 'invalid') { Die 2 '.gitignore : marqueurs engineering-framework incomplets ou dupliques, a corriger a la main' }

$ProfilePath = Join-Rel $Target 'engineering-framework/project/project-profile.yml'
$ProfileAction = if (Test-Path -LiteralPath $ProfilePath) { 'keep' } else { 'create' }

# --- Compte rendu du plan --------------------------------------------------------------------------------------
function Show-List([string]$title, [string[]]$items) {
    if (@($items).Count -eq 0) { return }
    Say ("$title (" + @($items).Count + ') :')
    $items | Select-Object -First 20 | ForEach-Object { Say "  - $_" }
    if (@($items).Count -gt 20) { Say ('  ... et ' + (@($items).Count - 20) + ' autre(s)') }
}
function Describe-Block([string]$action) {
    switch ($action) {
        'create' { return 'cree avec le bloc du framework' }
        'append' { return 'bloc ajoute en fin de fichier' }
        'replace' { return 'bloc du framework mis a jour si necessaire (le reste du fichier est conserve)' }
        'symlink' { return 'lien symbolique, non modifie : ajouter le bloc a la main' }
    }
}
$shortCommit = if ($SrcCommit.Length -gt 12) { $SrcCommit.Substring(0, 12) } else { $SrcCommit }
Say "Projet : $Target"
Say "Framework : $SrcVersion ($RefName, commit $shortCommit) - $Transition"
Say "Packs : $PacksValue"
Say ("Fichiers du framework : " + $Plan.add.Count + ' ajout(s), ' + $Plan.update.Count + ' mise(s) a jour, ' + $Plan.same.Count +
    ' inchange(s), ' + $Plan.delete.Count + ' suppression(s)')
Show-List 'Fichiers du framework modifies localement' $Plan.conflict
Show-List 'Fichiers retires de cette version mais modifies localement' $Plan['conflict-delete']
if ($ProfileAction -eq 'create') { Say 'Profil projet : cree (versions detectees renseignees, champs metier et securite a completer)' }
else { Say 'Profil projet : conserve tel quel' }
Say ('CLAUDE.md : ' + (Describe-Block $ClaudeAction))
Say ('.gitignore : ' + (Describe-Block $GitignoreAction))
if ($FlatLegacy) { Warn "fichiers d'une toute premiere installation 1.x detectes a la racine du projet (ENGINEERING-FRAMEWORK.md, policies/, checklists/...) : non geres par cet installateur, a retirer a la main apres verification" }

if ($Plan.blocked.Count -gt 0) {
    Show-List 'Emplacements de fichiers du framework occupes par un dossier' $Plan.blocked
    if (-not $DryRun) { Say 'Aucune modification effectuee : deplacer ces dossiers, puis relancer l''installation.'; Remove-Tmp; exit 3 }
    Say 'L''installation reelle s''arreterait sans rien modifier.'
}
if ($NConflict -gt 0) {
    switch ($OnModified) {
        'abort' {
            if ($DryRun) { Say 'L''installation reelle s''arreterait sans rien modifier : choisir -OnModified keep ou overwrite.' }
            else {
                Say 'Aucune modification effectuee. Comparer ces fichiers a la nouvelle version, puis relancer avec'
                Say '-OnModified keep (conserver vos versions) ou -OnModified overwrite (remplacer, apres sauvegarde).'
                Remove-Tmp
                exit 3
            }
        }
        'keep' { Say 'Ces fichiers modifies seront conserves tels quels (-OnModified keep).' }
        'overwrite' { Say 'Ces fichiers modifies seront remplaces apres sauvegarde (-OnModified overwrite).' }
    }
}
if ($DryRun) { Say 'Simulation (-DryRun) : aucune modification effectuee.'; Remove-Tmp; exit 0 }

# --- Application, avec journal et restauration automatique -----------------------------------------------------
$Invariant = [System.Globalization.CultureInfo]::InvariantCulture
$stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss', $Invariant)
$BackupRel = "engineering-framework/.backups/$stamp"
$n = 1
while (Test-Path -LiteralPath (Join-Rel $Target $BackupRel)) { $BackupRel = "engineering-framework/.backups/$stamp-$n"; $n++ }
$Journal = New-Object System.Collections.Generic.List[object]
$script:Ops = 0
$FailAfter = 0
if ($env:ENGSTD_INSTALL_FAIL_AFTER -cmatch '^[0-9]+$') { $FailAfter = [int]$env:ENGSTD_INSTALL_FAIL_AFTER } # reserve aux tests

function Invoke-Rollback {
    [Console]::Error.WriteLine("Restauration de l'etat initial...")
    $failed = $false
    for ($i = $Journal.Count - 1; $i -ge 0; $i--) {
        $e = $Journal[$i]
        $path = Join-Rel $Target $e.Rel
        try {
            switch ($e.Kind) {
                'M' {
                    if (Test-Link $path) { Remove-Item -LiteralPath $path -Force }
                    [System.IO.File]::Copy((Join-Rel $Target $e.Backup), $path, $true)
                }
                'L' {
                    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force }
                    New-Item -ItemType SymbolicLink -Path $path -Value $e.Backup | Out-Null
                }
                'C' { if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Force } }
                'D' {
                    if ((Test-Path -LiteralPath $path -PathType Container) -and @(Get-ChildItem -LiteralPath $path -Force).Count -eq 0) {
                        Remove-Item -LiteralPath $path -Force
                    }
                }
            }
        } catch {
            if ($e.Kind -ne 'D') { $failed = $true }
        }
    }
    if ($failed) {
        [Console]::Error.WriteLine('Erreur : la restauration a echoue ; journal des operations :')
        foreach ($e in $Journal) { [Console]::Error.WriteLine(($e.Kind + ' ' + $e.Rel + ' ' + $e.Backup)) }
        Remove-Tmp
        exit 6
    }
}
function Add-Entry([string]$kind, [string]$rel, [string]$backup) {
    $Journal.Add([pscustomobject]@{ Kind = $kind; Rel = $rel; Backup = $backup })
}
function Step {
    $script:Ops++
    if ($FailAfter -gt 0 -and $script:Ops -ge $FailAfter) { throw "panne injectee apres $($script:Ops) operation(s) (ENGSTD_INSTALL_FAIL_AFTER)" }
}
function New-Dirs([string]$rel) {
    $acc = ''
    foreach ($part in $rel.Split('/')) {
        if (-not $part) { continue }
        $acc = if ($acc) { "$acc/$part" } else { $part }
        $path = Join-Rel $Target $acc
        if (-not (Test-Path -LiteralPath $path -PathType Container)) {
            if (Test-Path -LiteralPath $path) { throw "$acc existe et n'est pas un dossier" }
            New-Item -ItemType Directory -Path $path | Out-Null
            Add-Entry 'D' $acc ''
        }
    }
}
function Backup-File([string]$rel) {
    $path = Join-Rel $Target $rel
    if (Test-Link $path) {
        Add-Entry 'L' $rel ([string]((Get-Item -LiteralPath $path -Force).Target | Select-Object -First 1))
        return
    }
    $backupRel = "$BackupRel/$rel"
    New-Dirs ($backupRel.Substring(0, $backupRel.LastIndexOf('/')))
    Add-Entry 'C' $backupRel ''
    [System.IO.File]::Copy($path, (Join-Rel $Target $backupRel), $true)
    Add-Entry 'M' $rel $backupRel
}
function Write-FrameworkFile([string]$rel, [string]$contentPath) {
    if ($rel.Contains('/')) { New-Dirs ($rel.Substring(0, $rel.LastIndexOf('/'))) }
    $path = Join-Rel $Target $rel
    if ((Test-Path -LiteralPath $path) -or (Test-Link $path)) { Backup-File $rel } else { Add-Entry 'C' $rel '' }
    Add-Entry 'C' "$rel.engstd-tmp" ''
    [System.IO.File]::Copy($contentPath, "$path.engstd-tmp", $true)
    if (Test-Link $path) { Remove-Item -LiteralPath $path -Force }
    [System.IO.File]::Copy("$path.engstd-tmp", $path, $true)
    Remove-Item -LiteralPath "$path.engstd-tmp" -Force
    Step
}
function Write-FrameworkText([string]$rel, [string]$text, [System.Text.Encoding]$encoding = $Utf8NoBom) {
    $tmpFile = Join-Path $script:Tmp ('out-' + [System.Guid]::NewGuid().ToString('N'))
    [System.IO.File]::WriteAllText($tmpFile, $text, $encoding)
    Write-FrameworkFile $rel $tmpFile
}
function Remove-FrameworkFile([string]$rel) {
    Backup-File $rel
    Remove-Item -LiteralPath (Join-Rel $Target $rel) -Force
    Step
}

$script:Applying = $true
$completed = $false
try {
    New-Dirs 'engineering-framework/project'
    New-Dirs $BackupRel

    $toWrite = @($Plan.add) + @($Plan.update)
    if ($OnModified -eq 'overwrite') { $toWrite += @($Plan.conflict) }
    foreach ($rel in $toWrite) { Write-FrameworkFile $rel (Get-SrcPath $rel) }
    $toRemove = @($Plan.delete)
    if ($OnModified -eq 'overwrite') { $toRemove += @($Plan['conflict-delete']) }
    foreach ($rel in $toRemove) { Remove-FrameworkFile $rel }

    # Verification d'integrite.
    foreach ($rel in $Files) {
        if ($OnModified -eq 'keep' -and $Plan.conflict -ccontains $rel) { continue }
        $path = Join-Rel $Target $rel
        if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or (Test-Link $path)) { throw "fichier manquant apres copie : $rel" }
        if ((Get-NormHash $path) -ne $NewHash[$rel]) { throw "empreinte inattendue apres copie : $rel" }
    }

    # Manifeste.
    $manifest = New-Object System.Text.StringBuilder
    [void]$manifest.Append((T "# Manifeste d'installation engineering-standards $SrcVersion \u2014 g\u00e9r\u00e9 par l'installateur, ne pas modifier.") + "`n")
    [void]$manifest.Append((T '# Empreintes SHA-256 (retours chariot retir\u00e9s) des fichiers install\u00e9s, pour d\u00e9tecter les modifications locales.') + "`n")
    foreach ($rel in $Files) {
        if ($OnModified -eq 'keep' -and $Plan.conflict -ccontains $rel) {
            if ($KnownFirst.ContainsKey($rel)) { [void]$manifest.Append($KnownFirst[$rel] + "`n") }
        } else {
            [void]$manifest.Append($NewHash[$rel] + "  $rel`n")
        }
    }
    if ($OnModified -eq 'keep') {
        foreach ($rel in $Plan['conflict-delete']) { if ($KnownFirst.ContainsKey($rel)) { [void]$manifest.Append($KnownFirst[$rel] + "`n") } }
    }
    Write-FrameworkText 'engineering-framework/.install-manifest' $manifest.ToString()

    # Verrou de version.
    $trackText = if ($Track) { 'true' } else { 'false' }
    $lockLines = @(
        (T "# Verrou de version du framework engineering-standards \u2014 g\u00e9r\u00e9 par l'installateur, ne pas modifier \u00e0 la main."),
        (T '# Une r\u00e9installation reprend cette version ; pour en changer : --update ou --version (install.sh), -Update ou -Version (install.ps1).'),
        'schema_version: 1',
        "version: `"$SrcVersion`"",
        "ref: `"$RefName`"",
        "commit: `"$SrcCommit`"",
        "source: `"$SrcOrigin`"",
        "packs: `"$PacksValue`"",
        "track_project_config: `"$trackText`"",
        ('installed_at: "' + [DateTime]::UtcNow.ToString("yyyy-MM-dd'T'HH':'mm':'ss'Z'", $Invariant) + '"'),
        "installer: `"install.ps1 $InstallerVersion`"")
    Write-FrameworkText 'engineering-framework/project/framework.lock' (($lockLines -join "`n") + "`n")

    # Profil projet : cree seulement s'il manque.
    if ($ProfileAction -eq 'create') {
        $profileText = [System.IO.File]::ReadAllText((Join-Rel $Src 'engineering-framework/project/project-profile.yml'))
        function Set-Field([string]$text, [string]$key, [string]$value) {
            if (-not $value) { return $text }
            return [regex]::Replace($text, '(?m)^([ \t]*' + [regex]::Escape($key) + ':[ \t]*)"REPLACE_ME"', ('${1}"' + $value.Replace('$', '$$') + '"'))
        }
        if ($BuildTool) {
            $profileText = Set-Field $profileText 'language' 'Java'
            $profileText = Set-Field $profileText 'build_tool' $BuildTool
        }
        $profileText = Set-Field $profileText 'java_version' $JavaVersion
        $profileText = Set-Field $profileText 'spring_boot_version' $SpringBootVersion
        if ($AngularVersion) { $profileText = Set-Field $profileText 'framework' 'Angular' }
        $profileText = Set-Field $profileText 'angular_version' $AngularVersion
        $profileText = Set-Field $profileText 'typescript_version' $TsVersion
        $profileText = Set-Field $profileText 'package_manager' $PackageManager
        if ($CiList.Count -gt 0) { $profileText = Set-Field $profileText 'ci' ($CiList -join ', ') }
        Write-FrameworkText 'engineering-framework/project/project-profile.yml' $profileText
    }

    # Blocs CLAUDE.md et .gitignore.
    function Set-Block([string]$rel, [string]$action, [string]$block, [string]$start, [string]$end) {
        if ($action -eq 'symlink') { return }
        $path = Join-Path $Target $rel
        switch ($action) {
            'create' { $out = $block }
            'append' {
                $existing = [System.IO.File]::ReadAllText($path, $Latin1)
                $out = $existing
                if ($existing.Length -gt 0 -and -not $existing.EndsWith("`n")) { $out += "`n" }
                $out += "`n" + $block
            }
            'replace' {
                $sb = New-Object System.Text.StringBuilder
                $skip = $false
                $original = [System.IO.File]::ReadAllText($path, $Latin1)
                $body = $original
                if ($body.EndsWith("`n")) { $body = $body.Substring(0, $body.Length - 1) }
                $rawLines = if ($original.Length -eq 0) { @() } else { @($body.Split("`n")) }
                foreach ($line in $rawLines) {
                    $l = $line.TrimEnd([char[]]" `t`r")
                    if ($l -ceq $start) { [void]$sb.Append($block); $skip = $true; continue }
                    if ($l -ceq $end) { $skip = $false; continue }
                    if (-not $skip) { [void]$sb.Append($line + "`n") }
                }
                $out = $sb.ToString()
                if ($out -ceq $original) { return }
            }
        }
        Write-FrameworkText $rel $out $Latin1
    }
    Set-Block 'CLAUDE.md' $ClaudeAction $ClaudeBlock $StartMark $EndMark
    Set-Block '.gitignore' $GitignoreAction $GitBlock $GitStart $GitEnd

    # commands.md : regenere a chaque installation depuis l'outillage detecte.
    $c = New-Object System.Collections.Generic.List[string]
    $c.Add((T '# Commandes de quality gate d\u00e9tect\u00e9es pour ce projet')); $c.Add('')
    $c.Add((T 'Fichier g\u00e9n\u00e9r\u00e9 par l''installateur \u00e0 partir de ce qui est r\u00e9ellement pr\u00e9sent dans ce d\u00e9p\u00f4t ; il est r\u00e9g\u00e9n\u00e9r\u00e9'))
    $c.Add((T '\u00e0 chaque installation (l''ancienne version est sauvegard\u00e9e dans `engineering-framework/.backups/`).'))
    $c.Add((T 'Les commandes exactes ex\u00e9cut\u00e9es par le moteur : `python3 engineering-framework/tools/engstd.py gate --dry-run`.'))
    $c.Add((T 'Mod\u00e8le g\u00e9n\u00e9rique : `core/quality-gates/commands.example.md`.')); $c.Add('')
    if ($PomRel) {
        $c.Add('## Backend : Maven'); $c.Add((T 'D\u00e9tect\u00e9 : `') + $PomRel + '`')
        $c.Add('- `./mvnw -B test`'); $c.Add('- `./mvnw -B verify`')
        if ($PomText.Contains('maven-checkstyle-plugin')) { $c.Add('- `./mvnw -B checkstyle:check`') } else { $c.Add((T '- maven-checkstyle-plugin absent du pom.xml : l''ajouter pour activer ce contr\u00f4le.')) }
        if ($PomText.Contains('spotbugs-maven-plugin')) { $c.Add('- `./mvnw -B spotbugs:check`') } else { $c.Add((T '- spotbugs-maven-plugin absent du pom.xml : l''ajouter pour activer ce contr\u00f4le.')) }
        if ($PomText.Contains('jacoco-maven-plugin')) { $c.Add('- `./mvnw -B jacoco:report`') } else { $c.Add('- jacoco-maven-plugin absent du pom.xml : l''ajouter pour mesurer la couverture.') }
        if ($PomText.Contains('spotless-maven-plugin')) { $c.Add('- `./mvnw -B spotless:check`') }
        if ($PomText.Contains('dependency-check-maven')) { $c.Add('- `./mvnw -B org.owasp:dependency-check-maven:check`') }
        $c.Add('')
    }
    if ($GradleRel) {
        $c.Add('## Backend : Gradle'); $c.Add((T 'D\u00e9tect\u00e9 : `') + $GradleRel + '`')
        $c.Add('- `./gradlew test`'); $c.Add('- `./gradlew build`')
        if ($GradleText.Contains('checkstyle')) { $c.Add('- `./gradlew checkstyleMain checkstyleTest`') } else { $c.Add((T "- plugin checkstyle absent de $GradleRel : l'ajouter pour activer ce contr\u00f4le.")) }
        if ($GradleText.Contains('spotbugs')) { $c.Add('- `./gradlew spotbugsMain`') } else { $c.Add((T "- plugin spotbugs absent de $GradleRel : l'ajouter pour activer ce contr\u00f4le.")) }
        if ($GradleText.Contains('jacoco')) { $c.Add('- `./gradlew jacocoTestReport`') } else { $c.Add("- plugin jacoco absent de $GradleRel : l'ajouter pour mesurer la couverture.") }
        if ($GradleText.Contains('spotless')) { $c.Add('- `./gradlew spotlessCheck`') }
        $c.Add('')
    }
    if (-not $PomRel -and -not $GradleRel) {
        $c.Add('## Backend')
        $c.Add((T 'Aucun pom.xml ni build.gradle(.kts) \u00e0 la racine ou sous backend/ : aucun outil de build backend d\u00e9tect\u00e9.')); $c.Add('')
    }
    if ($PkgRel) {
        switch ($PackageManager) {
            'pnpm' { $installCmd = 'pnpm install --frozen-lockfile'; $runPrefix = 'pnpm run' }
            'yarn' { $installCmd = 'yarn install --frozen-lockfile'; $runPrefix = 'yarn' }
            default { $installCmd = 'npm ci'; $runPrefix = 'npm run' }
        }
        $c.Add("## Frontend : $PackageManager"); $c.Add((T 'D\u00e9tect\u00e9 : `') + $PkgRel + '`')
        $c.Add('- `' + $installCmd + '`')
        if ($PkgText -cmatch '"lint"\s*:') { $c.Add('- `' + $runPrefix + ' lint`') } else { $c.Add((T '- aucun script \u00ab lint \u00bb dans package.json : en ajouter un pour activer ce contr\u00f4le.')) }
        if ($PkgText -cmatch '"test"\s*:') { $c.Add('- `' + $runPrefix + (T ' test -- --watch=false` (adapter l''option au lanceur de tests r\u00e9el)')) } else { $c.Add((T '- aucun script \u00ab test \u00bb dans package.json.')) }
        if ($PkgText -cmatch '"build"\s*:') { $c.Add('- `' + $runPrefix + ' build`') } else { $c.Add((T '- aucun script \u00ab build \u00bb dans package.json.')) }
        $tsconfigRel = if ($PkgDirRel) { "$PkgDirRel/tsconfig.json" } else { 'tsconfig.json' }
        if (Test-Path -LiteralPath (Join-Rel $Target $tsconfigRel) -PathType Leaf) { $c.Add('- `npx tsc --noEmit`') }
        $c.Add('')
    } else {
        $c.Add('## Frontend')
        $c.Add((T 'Aucun package.json \u00e0 la racine ou sous frontend/ : aucun gestionnaire de paquets frontend d\u00e9tect\u00e9.')); $c.Add('')
    }
    $c.Add('## CI')
    if ($CiList.Count -gt 0) {
        $c.Add((T 'D\u00e9tect\u00e9e dans ce d\u00e9p\u00f4t :'))
        foreach ($ci in $CiList) { $c.Add("- $ci") }
    } else {
        $c.Add((T 'Aucun fichier de configuration de CI d\u00e9tect\u00e9. En ajouter un (mod\u00e8les : `engineering-framework/integrations/ci/`) avant de consid\u00e9rer un contr\u00f4le comme appliqu\u00e9.'))
    }
    $c.Add('')
    $c.Add((T '## S\u00e9curit\u00e9 et cha\u00eene logicielle (non d\u00e9tect\u00e9es : \u00e0 brancher d\u00e9lib\u00e9r\u00e9ment)'))
    $c.Add((T '- `python3 engineering-framework/tools/engstd.py gate` ex\u00e9cute Semgrep, Trivy, Gitleaks, ZAP ou SonarQube s''ils sont install\u00e9s ; un outil absent donne NOT_RUN.'))
    $c.Add((T '- `trivy image <image:tag>` pour les images de conteneur.'))
    $c.Add((T '- Analyse dynamique uniquement sur une cible autoris\u00e9e (`params.dast_target_url` dans `engineering-framework/project/quality-gates.yml`).'))
    $c.Add('')
    $c.Add((T '## R\u00e8gles'))
    $c.Add((T '- \u00c9pingler les versions des outils en CI.'))
    $c.Add('- Conserver les rapports lisibles par machine comme artefacts de CI.')
    $c.Add('- Bloquer sur des seuils convenus, pas sur chaque avertissement informatif.')
    $c.Add('- Ne jamais afficher de secret dans les journaux de CI.')
    Write-FrameworkText 'engineering-framework/quality-gates/commands.md' (($c -join "`n") + "`n")

    $completed = $true
} catch {
    [Console]::Error.WriteLine('Erreur : ' + $_.Exception.Message)
    $script:Applying = $false
    Invoke-Rollback
    [Console]::Error.WriteLine("Etat initial restaure ; aucune modification n'a ete conservee.")
    Remove-Tmp
    exit 5
} finally {
    if (-not $completed -and $script:Applying) {
        # Interruption (Ctrl+C) : le bloc catch n'a pas ete execute.
        $script:Applying = $false
        Invoke-Rollback
    }
}
$script:Applying = $false

# Journal d'installation (non critique).
try {
    $log = @("Installation engineering-standards : $Transition",
        ('Date : ' + [DateTime]::UtcNow.ToString("yyyy-MM-dd'T'HH':'mm':'ss'Z'", $Invariant) + " ; installateur : install.ps1 $InstallerVersion"),
        "Source : $SrcOrigin ($RefName, commit $SrcCommit)",
        "Packs : $PacksValue ; option -OnModified : $OnModified",
        'Fichiers sauvegardes ici avant remplacement ou suppression (arborescence relative au projet).',
        'Operations :')
    foreach ($e in $Journal) { $log += ($e.Kind + ' ' + $e.Rel + $(if ($e.Backup) { '|' + $e.Backup } else { '' })) }
    Write-Text (Join-Rel $Target "$BackupRel/install.log") (($log -join "`n") + "`n")
} catch { Warn "journal d'installation non ecrit" }

Say "Installation terminee : engineering-standards $SrcVersion dans $Target"
Say "Sauvegardes et journal : $BackupRel/"
if ($OnModified -eq 'keep' -and $NConflict -gt 0) { Say "Fichiers modifies conserves : comparer avec la nouvelle version (depot engineering-standards, tag $RefName)." }
if ($ProfileAction -eq 'create') { Say 'Completer les champs metier et securite de engineering-framework/project/project-profile.yml (REPLACE_ME).' }
elseif ([System.IO.File]::ReadAllText($ProfilePath) -cnotmatch '(?m)^profile_version:\s*2') {
    Say 'Profil au format 1.x : voir "python3 engineering-framework/tools/engstd.py profile migrate --output <fichier>".'
}
function Test-Python([string[]]$command, [string]$code) {
    $pyArgs = @($command | Select-Object -Skip 1) + @('-c', $code)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { & $command[0] @pyArgs 2>$null | Out-Null; return ($LASTEXITCODE -eq 0) }
    catch { return $false }
    finally { $ErrorActionPreference = $previous }
}
$py = $null
foreach ($candidate in @(@('py', '-3'), @('python3'), @('python'))) {
    if (-not (Get-Command $candidate[0] -ErrorAction SilentlyContinue)) { continue }
    if (Test-Python $candidate 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)') { $py = $candidate; break }
}
if (-not $py) { Say 'Python 3.9+ introuvable : les skills fonctionneront en mode manuel (sans le moteur engstd).' }
elseif (-not (Test-Python $py 'import yaml')) {
    Say ("PyYAML absent : le moteur engstd ne pourra pas s'executer (installer PyYAML, par exemple : " + ($py -join ' ') + ' -m pip install --user PyYAML).')
}
else { Say ('Moteur : ' + ($py -join ' ') + ' engineering-framework/tools/engstd.py --help') }
Remove-Tmp
exit 0
} finally {
    Remove-Tmp
}
