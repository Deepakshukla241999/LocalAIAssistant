@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
PowerShell -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%start_localai.ps1" %*
exit /b %ERRORLEVEL%
