# Run the API locally without Docker (SQLite by default).
# For PostgreSQL, set DATABASE_URL in .env to your credentials, then use: alembic upgrade head

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
    .\.venv\Scripts\python -m pip install -r requirements.txt
}

Write-Host "DATABASE_URL from .env: $((Get-Content .env | Select-String '^DATABASE_URL=').Line)"
.\.venv\Scripts\python scripts\init_db.py
.\.venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
