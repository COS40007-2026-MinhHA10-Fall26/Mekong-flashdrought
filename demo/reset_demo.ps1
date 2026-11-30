$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$Target = Join-Path $RepoRoot "data\new_data\batch_2026_z_flashdrought_demo.csv"

if (Test-Path $Target) {
    git -C $RepoRoot rm -f "data/new_data/batch_2026_z_flashdrought_demo.csv"
    git -C $RepoRoot commit -m "chore(demo): reset data/new_data to clean pre-demo state"
    git -C $RepoRoot push origin main
    Write-Host "[+] Reset complete. main is back to clean pre-demo state."
} else {
    Write-Host "[*] Already clean (batch_2026_z_flashdrought_demo.csv not in data/new_data)."
}
