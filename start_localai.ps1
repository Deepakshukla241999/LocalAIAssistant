param(
    [switch]$NoBackend,
    [switch]$NoFrontend
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'

function Get-PythonCommand {
    if ($env:VIRTUAL_ENV) {
        $candidate = Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe'
        if (Test-Path $candidate) { return $candidate }
    }

    if (Test-Path $venvPython) { return $venvPython }

    $pyCommand = Get-Command py -ErrorAction SilentlyContinue
    if ($pyCommand) {
        return $pyCommand.Source
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand) {
        return $pythonCommand.Source
    }

    throw 'Python was not found in PATH. Install Python 3.11+ and re-run this script.'
}

$pythonCommand = Get-PythonCommand
if (-not (Test-Path $venvPython)) {
    Write-Host 'No project virtual environment detected. Creating .venv...' 
    & $pythonCommand -m venv (Join-Path $projectRoot '.venv')
    if (-not $?) {
        throw 'Failed to create the project virtual environment.'
    }
    $venvPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
}

if (-not (Test-Path $venvPython)) {
    throw "Python environment is missing at $venvPython"
}

$requirementsFile = Join-Path $projectRoot 'requirements.txt'
$requirementsHashFile = Join-Path $projectRoot '.venv\requirements.sha256'
if (Test-Path $requirementsFile) {
    $currentRequirementsHash = (Get-FileHash -Path $requirementsFile -Algorithm SHA256).Hash
    $previousRequirementsHash = ''
    if (Test-Path $requirementsHashFile) {
        $previousRequirementsHash = (Get-Content -Path $requirementsHashFile -Raw).Trim()
    }

    if (-not (Test-Path $requirementsHashFile) -or $previousRequirementsHash -ne $currentRequirementsHash) {
        Write-Host 'Installing/updating Python dependencies...'
        & $venvPython -m pip install --upgrade pip | Out-Null
        & $venvPython -m pip install -r $requirementsFile
        if (-not $?) {
            throw 'Failed to install project dependencies.'
        }
        $currentRequirementsHash | Set-Content -Path $requirementsHashFile -NoNewline
    }
}

if (-not $NoBackend) {
    $backendStdout = Join-Path $projectRoot 'logs\backend.stdout.log'
    $backendStderr = Join-Path $projectRoot 'logs\backend.stderr.log'
    $backendDir = Split-Path $backendStdout -Parent
    if (-not (Test-Path $backendDir)) {
        New-Item -ItemType Directory -Path $backendDir -Force | Out-Null
    }

    $backendProcess = Start-Process -FilePath $venvPython -ArgumentList @('-m', 'uvicorn', 'server:app', '--host', '0.0.0.0', '--port', '8000') -WorkingDirectory $projectRoot -RedirectStandardOutput $backendStdout -RedirectStandardError $backendStderr -WindowStyle Hidden -PassThru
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

    $frontendDir = Join-Path $projectRoot 'frontend'
    if (-not (Test-Path (Join-Path $frontendDir 'node_modules'))) {
        Write-Host 'Installing frontend dependencies...'
        & $npmCommand.Source --prefix $frontendDir install
        if (-not $?) {
            throw 'Failed to install frontend dependencies.'
        }
    }

    $frontendProcess = Start-Process -FilePath $npmCommand.Source -ArgumentList @('--prefix', 'frontend', 'run', 'dev', '--', '--host', '0.0.0.0') -WorkingDirectory $projectRoot -RedirectStandardOutput $frontendStdout -RedirectStandardError $frontendStderr -WindowStyle Hidden -PassThru
    Start-Sleep -Seconds 5
    try {
        Start-Process 'http://localhost:5173'
    } catch {
        Write-Host 'The browser did not open automatically. Open http://localhost:5173 manually.'
    }
    Write-Host "FRONTEND_PID=$($frontendProcess.Id)"
    Write-Host 'Frontend started on http://localhost:5173'
}

if ($NoBackend -and $NoFrontend) {
    throw 'Both backend and frontend were disabled.'
}
