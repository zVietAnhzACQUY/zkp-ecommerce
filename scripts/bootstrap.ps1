$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
function Check-Exit {if($LASTEXITCODE -ne 0){throw "Command failed: $LASTEXITCODE"}}
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TEMP=Join-Path (Get-Location) '.tmp';$env:TMP=$env:TEMP
if(-not(Test-Path .venv/Scripts/python.exe)){python -m venv .venv;Check-Exit}
& .venv/Scripts/python.exe -m pip install --only-binary=:all: -r requirements.lock;Check-Exit
npm ci --cache .tmp/npm-cache;Check-Exit
& .venv/Scripts/python.exe scripts/configure.py;Check-Exit
docker compose up -d --wait db;Check-Exit
& .venv/Scripts/python.exe -m alembic upgrade head;Check-Exit
& .venv/Scripts/python.exe scripts/provision-role.py;Check-Exit
& .venv/Scripts/python.exe scripts/seed.py;Check-Exit
& .venv/Scripts/python.exe scripts/generate_product_art.py;Check-Exit
& .venv/Scripts/python.exe scripts/seed_commerce.py;Check-Exit
if(-not(Test-Path artifacts/loyalty_threshold_v1/manifest.json) -or -not(Test-Path artifacts/business_operations_v1/manifest.json)){
    npm run vectors;Check-Exit
    npm run circuits:build;Check-Exit
}else{
    & .venv/Scripts/python.exe -m pytest tests/test_manifest.py -q;Check-Exit
}
& .venv/Scripts/python.exe scripts/seed_ecosystem.py;Check-Exit
npm run test:witness;Check-Exit
& .venv/Scripts/python.exe scripts/publish_research.py;Check-Exit
npm run web:build;Check-Exit
npm run apps:build;Check-Exit
Write-Host 'Ready. Run .\scripts\start.ps1. Demo password is in .env.'
