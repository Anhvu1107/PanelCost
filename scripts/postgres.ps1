param([switch]$Stop)
$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/.."
$bin = "$PWD/.local/node_modules/@embedded-postgres/windows-x64/native/bin"
$store = "$PWD/.local/data"
if ($Stop) {
  & "$bin/pg_ctl.exe" -D $store -m fast stop
  exit $LASTEXITCODE
}
if (!(Test-Path "$bin/postgres.exe")) {
  New-Item -ItemType Directory -Path .local -Force | Out-Null
  npm.cmd install --prefix .local --ignore-scripts --no-audit '@embedded-postgres/windows-x64@17.12.0-beta.19'
  if ($LASTEXITCODE) { throw 'npm install failed' }
}
if (!(Test-Path .env)) {
  if (Test-Path "$store/PG_VERSION") {throw 'Restore .env for existing cluster'}
  $dbpass = [Guid]::NewGuid().ToString('N')
  $demo = [Guid]::NewGuid().ToString('N')
  @("POSTGRES_PASSWORD=$dbpass","DATABASE_URL=postgresql+psycopg://panel:$dbpass@127.0.0.1:55432/panelcost","TEST_DATABASE_URL=postgresql+psycopg://panel:$dbpass@127.0.0.1:55432/panelcost_test","DEMO_PASSWORD=$demo","DEMO_DATE=2027-01-18","APP_ENV=development") | Set-Content .env -Encoding ascii
}
if (!(Get-Content .env | Where-Object { $_ -match '^ADMIN_PASSWORD=' })) {
  $adminPassword = [Guid]::NewGuid().ToString('N')
  [IO.File]::AppendAllText("$PWD/.env", "`r`nADMIN_PASSWORD=$adminPassword`r`n")
}
if (!(Test-Path "$store/PG_VERSION")) {
  $password = (Get-Content .env | Where-Object {$_ -match '^POSTGRES_PASSWORD='}) -replace '^POSTGRES_PASSWORD=', ''
  if (!$password) {throw 'POSTGRES_PASSWORD missing'}
  $password | Set-Content .local/initpass -Encoding ascii
  try {
    & "$bin/initdb.exe" -D $store -U panel -A scram-sha-256 --pwfile=.local/initpass --encoding=UTF8 --locale=C
    if ($LASTEXITCODE) {throw 'initdb failed'}
  } finally {Remove-Item -LiteralPath .local/initpass}
}
& "$bin/pg_ctl.exe" -D $store status
if ($LASTEXITCODE) {
 & "$bin/pg_ctl.exe" -D $store -l "$PWD/.local/pg.log" -o "-p 55432 -h 127.0.0.1" -w start
 if ($LASTEXITCODE) {throw 'pg_ctl failed'}
}
