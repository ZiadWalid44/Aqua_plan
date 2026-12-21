$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
Push-Location (Join-Path $RepoRoot "frontend")
try {
    npm run build
    if ($LASTEXITCODE -ne 0) {
        throw "Frontend build failed."
    }
    Write-Host "Static build created at frontend/dist/" -ForegroundColor Green
}
finally {
    Pop-Location
}