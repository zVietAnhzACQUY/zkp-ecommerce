param([switch]$Dev)
$ErrorActionPreference='Stop'
$taskRoot=Split-Path $PSScriptRoot -Parent
Set-Location -LiteralPath $taskRoot
foreach($port in @(8019,5179,5311,5312,5313,5314,5315,5316,5317,5318)){
    # Windows can retain PID 0 Listen records after the isolated browser servers close.
    # An exclusive loopback bind checks availability without stopping another process.
    $probe=[System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,$port)
    $probe.Server.ExclusiveAddressUse=$true
    try{$probe.Start()}
    catch{throw "Port $port cannot bind. Stop only this project's server or choose a new port consistently."}
    finally{$probe.Stop()}
}
New-Item -ItemType Directory -Force .local | Out-Null
$api=Start-Process -FilePath "$taskRoot\.venv\Scripts\python.exe" -ArgumentList @('-m','uvicorn','apps.api.app.main:app','--host','127.0.0.1','--port','8019','--no-access-log') -WorkingDirectory $taskRoot -WindowStyle Hidden -RedirectStandardOutput "$taskRoot\.local\api-out.log" -RedirectStandardError "$taskRoot\.local\api-error.log" -PassThru
$argsWeb=@('node_modules/vite/bin/vite.js')
if(-not $Dev){$argsWeb+= 'preview'}
$argsWeb+=@('--config','apps/web/vite.config.ts')
$web=Start-Process -FilePath (Get-Command node).Source -ArgumentList $argsWeb -WorkingDirectory $taskRoot -WindowStyle Hidden -RedirectStandardOutput "$taskRoot\.local\web-out.log" -RedirectStandardError "$taskRoot\.local\web-error.log" -PassThru
$ecosystem=Start-Process -FilePath (Get-Command node).Source -ArgumentList @('scripts/serve-ecosystem.mjs') -WorkingDirectory $taskRoot -WindowStyle Hidden -RedirectStandardOutput "$taskRoot\.local\ecosystem-out.log" -RedirectStandardError "$taskRoot\.local\ecosystem-error.log" -PassThru
@{ecosystem=$ecosystem.Id;ecosystemCreated=$ecosystem.StartTime.ToFileTimeUtc().ToString();api=$api.Id;web=$web.Id;apiCreated=$api.StartTime.ToFileTimeUtc().ToString();webCreated=$web.StartTime.ToFileTimeUtc().ToString();root=$taskRoot}|ConvertTo-Json|Set-Content .local/server-pids.json
Write-Host 'ABC Shop http://localhost:5311 | Wallet http://localhost:5314 | Demo apps http://localhost:5318/demo | API http://127.0.0.1:8019/docs'
