$ErrorActionPreference = "Stop"
$Project = Split-Path -Parent $PSScriptRoot
$RulesFile = Join-Path $PSScriptRoot "..\docs\GITIGNORE_ADDITIONS.txt"
$IgnoreFile = Join-Path $Project ".gitignore"

if (-not (Test-Path $RulesFile)) { throw "Ignore additions file not found: $RulesFile" }
if (-not (Test-Path $IgnoreFile)) { New-Item -ItemType File -Path $IgnoreFile | Out-Null }

$current = Get-Content -LiteralPath $IgnoreFile -Raw
$rules = Get-Content -LiteralPath $RulesFile
$missing = @($rules | Where-Object {
    $line = $_.Trim()
    $line -and -not $line.StartsWith("#") -and -not ($current -split "`r?`n" | Where-Object { $_.Trim() -eq $line })
})
if ($missing.Count -gt 0) {
    Add-Content -LiteralPath $IgnoreFile -Value "`r`n# Vercel migration additions"
    Add-Content -LiteralPath $IgnoreFile -Value $missing
}
Write-Host "Vercel migration ignore rules merged into .gitignore." -ForegroundColor Green
