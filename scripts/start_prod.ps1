$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $RepoRoot

$BindHost = "127.0.0.1"
$Port = 8000
$BaseUrl = "http://${BindHost}:${Port}"
$HealthUrl = "${BaseUrl}/api/v1/health"
$PidFile = Join-Path $RepoRoot "storage\logs\aquaplan_prod.pid"

$InUse = Get-NetTCPConnection -LocalAddress $BindHost -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($InUse) {
    Write-Error "Port ${Port} on ${BindHost} is already occupied (PID $($InUse[0].OwningProcess))."
    exit 1
}

if (-not (Test-Path (Join-Path $RepoRoot "frontend\dist\index.html"))) {
    Write-Error "frontend/dist/index.html not found. Run scripts/build.ps1 first."
    exit 1
}

$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "Python venv not found at .venv\Scripts\python.exe"
    exit 1
}

$env:AQUAPLAN_ENVIRONMENT = "production"

Push-Location (Join-Path $RepoRoot "backend")
& $VenvPython -m alembic upgrade head
Pop-Location

New-Item -ItemType Directory -Path (Join-Path $RepoRoot "storage\logs") -Force | Out-Null

$Proc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--host", $BindHost, "--port", "$Port" `
    -WorkingDirectory $RepoRoot `
    -WindowStyle Hidden `
    -PassThru

Set-Content -Path $PidFile -Value $Proc.Id -Encoding ascii

$Ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $Resp = Invoke-RestMethod -Uri $HealthUrl -TimeoutSec 2
        if ($Resp.status -eq "ok") {
            $Ready = $true
            break
        }
    }
    catch {}
}

if (-not $Ready) {
    if (-not $Proc.HasExited) { Stop-Process -Id $Proc.Id -Force }
    Remove-Item $PidFile -ErrorAction SilentlyContinue
    Write-Error "Server failed readiness check at ${HealthUrl}."
    exit 1
}

Write-Host "AquaPlan running at ${BaseUrl} (PID $($Proc.Id))" -ForegroundColor Green
Start-Process $BaseUrl