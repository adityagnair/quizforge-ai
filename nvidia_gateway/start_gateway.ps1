$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv-gateway\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Gateway environment is missing. Install nvidia_gateway\requirements.txt first.'
}

$stdout = Join-Path $env:TEMP 'nvidia-responses-gateway.stdout.log'
$stderr = Join-Path $env:TEMP 'nvidia-responses-gateway.stderr.log'
$process = Start-Process -FilePath $python `
    -ArgumentList @('-m', 'uvicorn', 'nvidia_gateway.server:app', '--host', '127.0.0.1', '--port', '8765', '--no-access-log') `
    -WorkingDirectory $root -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput $stdout -RedirectStandardError $stderr
Write-Output "Started local gateway process $($process.Id). Secrets and request bodies are not logged."
