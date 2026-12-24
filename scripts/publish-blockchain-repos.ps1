<#
.SYNOPSIS
  Beginner-friendly, SAFE master PowerShell script for publishing QMoosa PQC repos
  to your own GitHub account (Chatgpt009) using the official GitHub CLI (`gh`).

.DESCRIPTION
  SECURITY: Never paste passwords or tokens into chat or inside scripts!
  Sign in directly on your own computer with:  gh auth login

  This script respects GitHub rate limits by supporting ONLY:
    - `-Mode monorepo`         (1 repo holding all 100,000 projects — RECOMMENDED FIRST)
    - `-Mode blockchain-repos` (up to 40 repos: 1 per blockchain × 2,500 projects = 100,000 total)

  By default, `-DryRun` is ON so nothing is created or pushed until you pass `-Execute`.

.EXAMPLE
  # Preview what will happen (safe, no changes made):
  .\scripts\publish-blockchain-repos.ps1 -Mode monorepo

  # Publish the 1 master monorepo:
  .\scripts\publish-blockchain-repos.ps1 -Mode monorepo -Execute

  # Test publishing just the FIRST 1 blockchain repo:
  .\scripts\publish-blockchain-repos.ps1 -Mode blockchain-repos -MaxRepos 1 -Execute

  # Publish all 40 blockchain repos safely with polite 10-second pauses:
  .\scripts\publish-blockchain-repos.ps1 -Mode blockchain-repos -MaxRepos 40 -DelaySeconds 10 -Execute
#>

param(
  [ValidateSet("monorepo", "blockchain-repos")]
  [string]$Mode = "monorepo",
  [string]$Owner = "Chatgpt009",
  [ValidateSet("public", "private")]
  [string]$Visibility = "public",
  [ValidateRange(1, 40)]
  [int]$StartAt = 1,
  [ValidateRange(1, 40)]
  [int]$MaxRepos = 1,
  [ValidateRange(30, 300)]
  [int]$DelaySeconds = 60,
  [switch]$SetAbout,
  [switch]$Execute
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "=== QMoosa Safe GitHub Publisher ===" -ForegroundColor Cyan
Write-Host "Owner: $Owner | Mode: $Mode | Visibility: $Visibility | Execute: $($Execute.IsPresent)"

# Check prerequisites
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
  throw "git is not installed. Install Git for Windows first."
}
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  throw "GitHub CLI (gh) is not installed. Install it via: winget install GitHub.cli   then run: gh auth login"
}

if ($Execute) {
  $prevPref = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  & cmd /c "gh auth status >nul 2>&1"
  $authOk = ($LASTEXITCODE -eq 0)
  $ErrorActionPreference = $prevPref
  if (-not $authOk) {
    throw "Not logged into GitHub CLI yet. Run 'gh auth login' in your own terminal (NEVER share tokens in chat)."
  }
}

function Test-RemoteRepoExists {
  param([string]$FullName)
  $prevPref = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    & cmd /c "gh repo view `"$FullName`" >nul 2>&1"
    return ($LASTEXITCODE -eq 0)
  } finally {
    $ErrorActionPreference = $prevPref
  }
}

function Publish-SingleRepo {
  param(
    [string]$LocalPath,
    [string]$RepoName
  )
  $fullName = "$Owner/$RepoName"
  if (-not $Execute) {
    Write-Host "[DRY RUN] Would initialize git & publish '$fullName' from $LocalPath ($Visibility)" -ForegroundColor Yellow
    return
  }

  Push-Location $LocalPath
  try {
    if (-not (Test-Path ".git")) {
      & git init -b main | Out-Null
    }

    $gitName = (& git config user.name 2>$null)
    if ([string]::IsNullOrWhiteSpace($gitName)) {
      & git config user.name $Owner
    }
    $gitEmail = (& git config user.email 2>$null)
    if ([string]::IsNullOrWhiteSpace($gitEmail)) {
      & git config user.email "$Owner@users.noreply.github.com"
    }

    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & git add . 2>$null
    & git diff --cached --quiet
    $hasStagedChanges = ($LASTEXITCODE -ne 0)
    $ErrorActionPreference = $prevPref

    if ($hasStagedChanges) {
      & git commit -m "Initial QMoosa PQC factory commit" | Out-Null
      if ($LASTEXITCODE -ne 0) { throw "git commit failed in $LocalPath" }
    }

    if (-not (Test-RemoteRepoExists -FullName $fullName)) {
      Write-Host "Creating & pushing $fullName ..." -ForegroundColor Green
      & gh repo create $fullName "--$Visibility" --source=. --remote=origin --push
      if ($LASTEXITCODE -ne 0) { throw "Failed creating/pushing $fullName" }
    } else {
      Write-Host "Repo $fullName already exists — pushing updates..." -ForegroundColor Cyan
      & git push -u origin main
      if ($LASTEXITCODE -ne 0) { throw "Failed pushing updates to $fullName" }
    }
  } finally {
    Pop-Location
  }
}

function Update-RepoAbout {
  param(
    [string]$FullName,
    [string]$Description,
    [string]$Homepage,
    [string[]]$Topics
  )
  if (-not $Execute) {
    Write-Host "[DRY RUN] Would update About on '$FullName' -> $Description | $Homepage" -ForegroundColor Yellow
    return
  }
  $prevPref = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    & gh repo edit $FullName --description $Description --homepage $Homepage
    foreach ($t in $Topics) {
      & gh repo edit $FullName --add-topic $t 2>$null | Out-Null
    }
  } finally {
    $ErrorActionPreference = $prevPref
  }
}

if ($Mode -eq "monorepo") {
  Publish-SingleRepo -LocalPath $Root -RepoName "qmoosa-pqc-omniverse-factory"
  if ($SetAbout) {
    Update-RepoAbout `
      -FullName "$Owner/qmoosa-pqc-omniverse-factory" `
      -Description "Open-source PQC architecture blueprint: 100k unique 3-4 letter ticker registry across 40 blockchains, Lean 4.37.1 proofs (verified), Rattle .rt scaffold, 5W1H inventory, CBOM & Pages explorer. Not live tokens." `
      -Homepage "https://$($Owner.ToLower()).github.io/qmoosa-pqc-omniverse-factory/" `
      -Topics @("post-quantum-cryptography", "lean4", "cbom", "pqc", "rattle", "github-pages")
  }
  if (-not $Execute) {
    Write-Host "`nTo actually publish, re-run with -Execute." -ForegroundColor Gray
  }
  exit 0
}

$ReposDir = Join-Path $Root "blockchain-repos"
$ManifestPath = Join-Path $ReposDir "repos-manifest.json"
if (-not (Test-Path $ManifestPath)) {
  Write-Host "Generating 40 blockchain repos locally first..." -ForegroundColor Yellow
  & python (Join-Path $Root "scripts\build_40_blockchain_repos.py")
  if ($LASTEXITCODE -ne 0) { throw "build_40_blockchain_repos.py failed." }
}

$manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json
$selected = $manifest | Select-Object -Skip ($StartAt - 1) -First $MaxRepos

$count = 0
foreach ($item in $selected) {
  $count++
  $globalIdx = $StartAt + $count - 1
  $localPath = Join-Path $ReposDir $item.repoName
  Write-Host "`n[$globalIdx/$($manifest.Count)] $($item.chainName) -> $($item.repoName) ($($item.projectCount) projects)" -ForegroundColor Cyan
  Publish-SingleRepo -LocalPath $localPath -RepoName $item.repoName
  if ($SetAbout) {
    $desc = "$($item.chainName) PQC blueprint: $($item.projectCount) unique 3-4 letter ticker specs, Lean 4.37.1 proofs (verified), Rattle .rt scaffold, 5W1H inventory, CBOM & live Pages app. Research only - not live tokens."
    Update-RepoAbout `
      -FullName "$Owner/$($item.repoName)" `
      -Description $desc `
      -Homepage $item.pagesUrl `
      -Topics @("post-quantum-cryptography", "lean4", "cbom", "rattle", "github-pages", $item.chainId)
  }

  if ($Execute -and $count -lt $selected.Count) {
    Write-Host "Pausing $DelaySeconds seconds to respect GitHub secondary rate limits..." -ForegroundColor Gray
    Start-Sleep -Seconds $DelaySeconds
  }
}

if (-not $Execute) {
  Write-Host "`nDry run complete. Nothing was pushed. Add -Execute when ready (test with -MaxRepos 1 first!)." -ForegroundColor Gray
} else {
  Write-Host "`nDone! Check your profile: https://github.com/$Owner" -ForegroundColor Green
}
