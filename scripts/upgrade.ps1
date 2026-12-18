$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
function Check-Exit {if($LASTEXITCODE -ne 0){throw "Command failed: $LASTEXITCODE"}}
if(-not(Test-Path .venv/Scripts/python.exe)){throw 'Run bootstrap.ps1 on a new machine first.'}
if(Test-Path .local/server-pids.json){& .\scripts\stop.ps1}
docker compose up -d --no-deps --wait db;Check-Exit
& .venv/Scripts/python.exe -m alembic upgrade head;Check-Exit
& .venv/Scripts/python.exe scripts/provision-role.py;Check-Exit
& .venv/Scripts/python.exe scripts/seed.py;Check-Exit
& .venv/Scripts/python.exe scripts/seed_commerce.py;Check-Exit
& .venv/Scripts/python.exe scripts/seed_ecosystem.py;Check-Exit
& .venv/Scripts/python.exe scripts/publish_research.py;Check-Exit
& .venv/Scripts/python.exe -m pytest tests/test_manifest.py -q;Check-Exit
npm run web:build;Check-Exit
npm run apps:build;Check-Exit
& .\scripts\start.ps1
Write-Host 'Product upgraded without rebuilding circuits or resetting existing data.'
