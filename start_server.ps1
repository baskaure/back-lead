# Script PowerShell pour démarrer le serveur
Set-Location $PSScriptRoot
.\venv\Scripts\Activate.ps1
Write-Host "Starting server on http://localhost:8000..." -ForegroundColor Green
uvicorn main:app --reload --host 0.0.0.0 --port 8000

