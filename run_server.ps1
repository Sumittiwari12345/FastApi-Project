# Run the API on this machine without Docker (server mode: all interfaces, no reload).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
}

Write-Host "Starting server (no Docker) on http://0.0.0.0:8000"
Write-Host "DATABASE_URL from .env: $((Get-Content .env | Select-String '^DATABASE_URL=').Line)"
.\.venv\Scripts\python scripts\init_db.py
.\.venv\Scripts\uvicorn app.main:app --host 0.0.0.0 --port 8000
