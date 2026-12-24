<#
.SYNOPSIS
  Automatically sets the GitHub "About" section (description, Pages URL, topics),
  enables GitHub Pages (Source: GitHub Actions), and triggers `pages.yml` on ALL
  existing QMoosa repositories under Chatgpt009 — no manual clicking required!

.EXAMPLE
  # Safe preview (no changes made):
  powershell -ExecutionPolicy Bypass -File .\scripts\enable-pages-and-about.ps1

  # Run live on the master monorepo + all existing blockchain repos:
  powershell -ExecutionPolicy Bypass -File .\scripts\enable-pages-and-about.ps1 -Execute
#>

param(
  [string]$Owner = "Chatgpt009",
  [ValidateRange(1, 30)]
  [int]$DelaySeconds = 2,
  [switch]$Execute
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$ManifestPath = Join-Path $Root "blockchain-repos\repos-manifest.json"

if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
  throw "GitHub CLI (gh) not found. Install it and run 'gh auth login'."
}

if ($Execute) {
  $prev = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  & cmd /c "gh auth status >nul 2>&1"
  $authOk = ($LASTEXITCODE -eq 0)
  $ErrorActionPreference = $prev
  if (-not $authOk) {
    throw "Not logged in to gh. Run 'gh auth login' in your terminal first."
  }
}

$targets = @(
  @{
    RepoName = "qmoosa-pqc-omniverse-factory"
    Description = "Open-source PQC architecture blueprint: 100k unique 3-4 letter ticker registry across 40 blockchains, Lean 4.37.1 proofs (verified), Rattle .rt scaffold, 5W1H inventory, CBOM & Pages explorer. Not live tokens."
    Homepage = "https://$($Owner.ToLower()).github.io/qmoosa-pqc-omniverse-factory/"
    Topics = @("post-quantum-cryptography", "lean4", "cbom", "pqc", "rattle", "github-pages")
  }
)

if (Test-Path $ManifestPath) {
  $manifest = Get-Content $ManifestPath -Raw | ConvertFrom-Json
  foreach ($item in $manifest) {
    $targets += @{
      RepoName = $item.repoName
      Description = "$($item.chainName) PQC blueprint: $($item.projectCount) unique 3-4 letter ticker specs, Lean 4.37.1 proofs (verified), Rattle .rt scaffold, 5W1H inventory, CBOM & live Pages app. Research only - not live tokens."
      Homepage = $item.pagesUrl
      Topics = @("post-quantum-cryptography", "lean4", "cbom", "rattle", "github-pages", $item.chainId)
    }
  }
}

function Invoke-QuietGh {
  param([string[]]$GhArgs)
  $prev = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    & gh @GhArgs 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
  } finally {
    $ErrorActionPreference = $prev
  }
}

Write-Host "=== QMoosa About + GitHub Pages Auto-Enabler ===" -ForegroundColor Cyan
Write-Host "Owner: $Owner | Targets: $($targets.Count) | Execute: $($Execute.IsPresent)"

$updated = 0
$skipped = 0

foreach ($t in $targets) {
  $full = "$Owner/$($t.RepoName)"
  if (-not $Execute) {
    Write-Host "[DRY RUN] $full -> Pages(workflow) + About + $($t.Homepage)" -ForegroundColor Yellow
    continue
  }

  if (-not (Invoke-QuietGh -GhArgs @("repo", "view", $full))) {
    Write-Host "[SKIP] $full (not created on GitHub yet)" -ForegroundColor DarkGray
    $skipped++
    continue
  }

  Write-Host "[LIVE] Updating $full ..." -ForegroundColor Green
  [void](Invoke-QuietGh -GhArgs @("repo", "edit", $full, "--description", $t.Description, "--homepage", $t.Homepage))
  $topicList = ($t.Topics -join ",")
  [void](Invoke-QuietGh -GhArgs @("repo", "edit", $full, "--add-topic", $topicList))

  # Enable GitHub Pages with GitHub Actions workflow source (POST create, or PUT update if already enabled)
  $pagesOk = Invoke-QuietGh -GhArgs @("api", "-X", "POST", "repos/$full/pages", "-f", "build_type=workflow")
  if (-not $pagesOk) {
    $pagesOk = Invoke-QuietGh -GhArgs @("api", "-X", "PUT", "repos/$full/pages", "-f", "build_type=workflow")
  }
  if ($pagesOk) {
    [void](Invoke-QuietGh -GhArgs @("workflow", "run", "pages.yml", "--repo", $full))
    Write-Host "       Pages enabled & workflow triggered -> $($t.Homepage)" -ForegroundColor Cyan
  } else {
    Write-Host "       Note: Enable Pages manually in Settings -> Pages -> GitHub Actions for $full" -ForegroundColor Yellow
  }

  $updated++
  Start-Sleep -Seconds $DelaySeconds
}

if (-not $Execute) {
  Write-Host "`nDry run complete. Re-run with -Execute to enable About + GitHub Pages on all existing repos." -ForegroundColor Gray
} else {
  Write-Host "`nDone! Updated: $updated repos | Skipped (not created yet): $skipped" -ForegroundColor Green
}
