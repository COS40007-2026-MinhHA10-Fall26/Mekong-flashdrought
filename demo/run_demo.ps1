$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Src = Join-Path $PSScriptRoot "batch_2026_z_flashdrought_demo.csv"
$Dst = Join-Path $RepoRoot "data\new_data\batch_2026_z_flashdrought_demo.csv"

Copy-Item -Path $Src -Destination $Dst -Force
git -C $RepoRoot add "data/new_data/batch_2026_z_flashdrought_demo.csv"
git -C $RepoRoot commit -m "demo: ingest 2026 flash-drought batch (pentads 15-66)"
git -C $RepoRoot push origin main
Write-Host "[+] Pushed 2026 flash-drought batch. Watch GitHub Actions run, then run .\demo\open_latest_map.ps1"
