# QMoosa PQC Omniverse Factory — Bootstrap & Verify (Windows PowerShell 5.1)
param(
  [switch]$Generate100k,
  [switch]$ServeWeb
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Write-Host "=== QMoosa PQC Omniverse Factory ===" -ForegroundColor Cyan
Write-Host "Root: $Root"

if (Get-Command lean -ErrorAction SilentlyContinue) {
  Write-Host "`n[1/4] Verifying Lean 4.37.1 formal proofs..." -ForegroundColor Yellow
  & lean "$Root\lean-proofs\TokenomicsInvariants.lean"
  if ($LASTEXITCODE -ne 0) { throw "Lean verification failed." }
  Write-Host "Lean proofs verified OK." -ForegroundColor Green
} else {
  Write-Warning "lean not found on PATH; install elan + leanprover/lean4:v4.37.1."
}

Write-Host "`n[2/4] Running CBOM SAST scanner & 5W1H inventory audit..." -ForegroundColor Yellow
& python "$Root\crypto-inventory\scan_cbom.py" | Out-Host
if ($LASTEXITCODE -ne 0) { throw "CBOM/5W1H audit failed." }

Write-Host "`n[3/4] Running Conway Automaton self-test..." -ForegroundColor Yellow
& python "$Root\engine\conway-automaton\conway_engine.py"
if ($LASTEXITCODE -ne 0) { throw "Conway engine test failed." }

if ($Generate100k) {
  Write-Host "`n[4/4] Generating 100,000-entry JSONL registry..." -ForegroundColor Yellow
  & python "$Root\registry\generate_registry.py" --count 100000 --format jsonl --out "$Root\registry\dist\tokens-100k.jsonl"
} else {
  Write-Host "`n[4/4] Skipping 100k generation (pass -Generate100k to build registry/dist/tokens-100k.jsonl)."
}

if ($ServeWeb) {
  Write-Host "`nServing GitHub Pages web app at http://localhost:8080 ..." -ForegroundColor Cyan
  & python -m http.server 8080 --directory "$Root"
}
