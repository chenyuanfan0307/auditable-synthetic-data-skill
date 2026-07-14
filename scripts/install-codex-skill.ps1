[CmdletBinding()]
param([switch]$Force)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $repoRoot 'skills\auditable-synthetic-data'
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skillsHome = Join-Path $codexHome 'skills'
$target = Join-Path $skillsHome 'auditable-synthetic-data'

if (-not (Test-Path -LiteralPath $source)) {
    throw "Skill source not found: $source"
}
if (Test-Path -LiteralPath $target) {
    if (-not $Force) {
        throw "Skill already exists at $target. Re-run with -Force to replace it."
    }
    Remove-Item -LiteralPath $target -Recurse -Force
}

New-Item -ItemType Directory -Path $skillsHome -Force | Out-Null
Copy-Item -LiteralPath $source -Destination $target -Recurse
Write-Output "Installed auditable-synthetic-data at $target"
