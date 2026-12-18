$ErrorActionPreference='Stop'
$taskRoot=Split-Path $PSScriptRoot -Parent
$file=Join-Path $taskRoot '.local/server-pids.json'
if(-not(Test-Path -LiteralPath $file)){Write-Host 'No server PID file. Stop foreground servers with Ctrl+C.';exit}
$saved=Get-Content -LiteralPath $file -Raw|ConvertFrom-Json
if($saved.root -ne $taskRoot){throw 'PID file belongs to another workspace.'}
foreach($kind in @('ecosystem','api','web')){
    $id=$saved.$kind
    if(-not $id){continue}
    $p=Get-CimInstance Win32_Process -Filter "ProcessId=$id"
    $created=$saved.($kind+'Created')
    if(-not $p){continue}
    # CIM truncates sub-microsecond creation time; use the same .NET API as start.ps1.
    $liveCreated=(Get-Process -Id $id).StartTime.ToFileTimeUtc().ToString()
    if($liveCreated -eq $created -and (($p.CommandLine -like '*uvicorn apps.api.app.main:app*') -or ($p.CommandLine -like '*node_modules/vite/bin/vite.js*') -or ($p.CommandLine -like '*scripts/serve-ecosystem.mjs*'))){
        # Windows venv launcher has a Python child; stop only this validated process tree.
        & taskkill /PID $id /T /F | Out-Null
        if($LASTEXITCODE -ne 0){throw "Cannot stop validated $kind process."}
    }else{throw "PID identity mismatch for $kind; no process was stopped."}
}
Remove-Item -LiteralPath $file
Write-Host 'Stopped this project servers. Database and volumes preserved.'
