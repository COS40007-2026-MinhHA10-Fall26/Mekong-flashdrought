$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutHtml = Join-Path $PSScriptRoot "latest_live_map.html"
$MetaOut = Join-Path $PSScriptRoot "latest_meta.json"

git -C $RepoRoot fetch origin live-map --quiet
$html = (git -C $RepoRoot show "origin/live-map:region_risk_map.html") -join "`n"
$meta = (git -C $RepoRoot show "origin/live-map:risk_map_meta.json") -join "`n"
[System.IO.File]::WriteAllText($OutHtml, $html, (New-Object System.Text.UTF8Encoding($false)))
[System.IO.File]::WriteAllText($MetaOut, $meta, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "[+] Synced live heatmap from origin/live-map:"
Write-Host $meta
Start-Process $OutHtml
