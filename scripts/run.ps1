param(
 [ValidateSet('review','before','after')][string]$Scenario='review',
 [switch]$Install,
 [switch]$PrepareOnly
)
$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$env:PYTHONUTF8='1'
if (!(Test-Path .venv/Scripts/python.exe)) {
    uv venv --python 3.12 .venv
    if ($LASTEXITCODE) {throw 'uv venv failed'}
    $Install=$true
}
if ($Install -or !(Test-Path frontend/node_modules/vite)) {
    uv pip sync backend/requirements.txt
    if ($LASTEXITCODE) {throw 'uv pip sync failed'}
    npm.cmd --prefix frontend ci
    if ($LASTEXITCODE) {throw 'npm ci failed'}
}
& "$PSScriptRoot/postgres.ps1"
$flags=@()
if ($PrepareOnly) {$flags+='--prepare'}
& .venv/Scripts/python scripts/launch.py $Scenario @flags
if ($LASTEXITCODE) {throw 'PanelCost startup failed'}
