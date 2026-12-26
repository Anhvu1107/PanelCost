$ErrorActionPreference='Stop'
$password = (Get-Content -LiteralPath "$PSScriptRoot/../.env" | Where-Object { $_ -match '^ADMIN_PASSWORD=' }) -replace '^ADMIN_PASSWORD=', ''
if (!$password) { throw 'ADMIN_PASSWORD missing. Run scripts/run.ps1 first.' }
Set-Clipboard -Value $password
Write-Host 'Copied initial admin password. Use your new password if you changed it.'
