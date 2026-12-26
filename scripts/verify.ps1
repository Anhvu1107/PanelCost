$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$env:PYTHONUTF8='1'
function Invoke-PanelCheck {
    param([string]$File,[string[]]$Arguments)
    & $File @Arguments
    if ($LASTEXITCODE) {throw "Failed $File $Arguments"}
}
Invoke-PanelCheck .venv/Scripts/alembic @('check')
Invoke-PanelCheck .venv/Scripts/ruff @('format','--check','backend','scripts')
Invoke-PanelCheck .venv/Scripts/ruff @('check','backend','scripts')
Invoke-PanelCheck .venv/Scripts/python @('-m','pytest','-q')
foreach($task in 'typecheck','lint','build') {
    Invoke-PanelCheck npm.cmd @('--prefix','frontend','run',$task)
}
Invoke-PanelCheck .venv/Scripts/python @('scripts/browser.py')
Invoke-PanelCheck .venv/Scripts/python @('scripts/check_authenticated.py')
