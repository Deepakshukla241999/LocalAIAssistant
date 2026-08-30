param(
    [switch]$NoBackend,
    [switch]$NoFrontend
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'

if (-not (Test-Path $venvPython)) {
    throw "Missing Python virtual environment at $venvPython"
}

if (-not $NoBackend) {
    $backendStdout = Join-Path $projectRoot 'logs\backend.stdout.log'
    $backendStderr = Join-Path $projectRoot 'logs\backend.stderr.log'
    $backendDir = Split-Path $backendStdout -Parent
    if (-not (Test-Path $backendDir)) {
        New-Item -ItemType Directory -Path $backendDir -Force | Out-Null
    }

    $backendProcess = Start-Process -FilePath $venvPython -ArgumentList @('-m', 'uvicorn', 'server:app', '--host', '0.0.0.0', '--port', '8000') -WorkingDirectory $projectRoot -RedirectStandardOutput $backendStdout -RedirectStandardError $backendStderr -PassThru
    Write-Host "BACKEND_PID=$($backendProcess.Id)"
    Write-Host 'Backend started on http://localhost:8000'
}

if (-not $NoFrontend) {
    $frontendStdout = Join-Path $projectRoot 'logs\frontend.stdout.log'
    $frontendStderr = Join-Path $projectRoot 'logs\frontend.stderr.log'
    $frontendDir = Split-Path $frontendStdout -Parent
    if (-not (Test-Path $frontendDir)) {
        New-Item -ItemType Directory -Path $frontendDir -Force | Out-Null
    }

    $npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $npmCommand) {
        $npmCommand = Get-Command npm -ErrorAction SilentlyContinue
    }

    if (-not $npmCommand) {
        throw 'npm was not found in PATH. Install Node.js and npm before starting the frontend.'
    }

    $frontendProcess = Start-Process -FilePath $npmCommand.Source -ArgumentList @('--prefix', 'frontend', 'run', 'dev', '--', '--host', '0.0.0.0') -WorkingDirectory $projectRoot -RedirectStandardOutput $frontendStdout -RedirectStandardError $frontendStderr -PassThru
    Write-Host "FRONTEND_PID=$($frontendProcess.Id)"
    Write-Host 'Frontend started on http://localhost:5173'
}

if ($NoBackend -and $NoFrontend) {
    throw 'Both backend and frontend were disabled.'
}
