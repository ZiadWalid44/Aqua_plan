$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
$PidFile = Join-Path $RepoRoot "storage\logs\aquaplan_prod.pid"

if (Test-Path $PidFile) {
    $TargetPid = [int](Get-Content $PidFile -Raw).Trim()
    $Proc = Get-Process -Id $TargetPid -ErrorAction SilentlyContinue
    if ($Proc) {
        Stop-Process -Id $TargetPid -Force
        Write-Host "Stopped AquaPlan (PID ${TargetPid})." -ForegroundColor Green
    }
    Remove-Item $PidFile -Force
} else {
    Write-Host "No running AquaPlan PID file found." -ForegroundColor Yellow
}