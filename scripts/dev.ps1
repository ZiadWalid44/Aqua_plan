$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $RepoRoot

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    throw "Python venv not found at .venv\Scripts\python.exe"
}

$env:AQUAPLAN_ENVIRONMENT = "development"

Push-Location (Join-Path $RepoRoot "backend")
& $VenvPython -m alembic upgrade head
Pop-Location

$BackendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
    -WorkingDirectory $RepoRoot `
    -PassThru

try {
    Push-Location (Join-Path $RepoRoot "frontend")
    npm run dev
    Pop-Location
}
finally {
    if ($BackendProc -and -not $BackendProc.HasExited) {
        Stop-Process -Id $BackendProc.Id -Force
    }
}