param([switch]$Database)
$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
if (Test-Path .local/active) {
  $file=(Get-Content -Raw .local/active).Trim()
  if ($file -notmatch '^stop-[0-9a-f]{32}$') {throw 'Unexpected launcher marker'}
  New-Item -ItemType File -Path (Join-Path '.local' $file) -Force | Out-Null
  for($i=0; $i -lt 60 -and (Test-Path .local/active); $i++) { Start-Sleep -Milliseconds 250 }
  if (Test-Path .local/active) {throw 'No launcher response. Check the original terminal.'}
  Write-Output 'PanelCost API and web stopped'
}
if ($Database) { & "$PSScriptRoot/postgres.ps1" -Stop }
