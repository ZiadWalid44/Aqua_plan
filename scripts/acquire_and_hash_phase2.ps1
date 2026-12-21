# scripts/acquire_and_hash_phase2.ps1
# Downloads publicly accessible Phase 2 datasets into data/raw/ and records SHA-256 checksums.
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $RepoRoot

$Dirs = @("data/raw", "data/external_sources", "data/interim", "data/processed", "data/sample", "docs/datasets")
foreach ($d in $Dirs) {
    New-Item -ItemType Directory -Path $d -Force | Out-Null
}

# 1. Attempt direct download of Mendeley dataset file (DOI: 10.17632/bjcs3rsfph.1)
$MendeleyUrl = "https://data.mendeley.com/public-files/datasets/bjcs3rsfph/files/data.xlsx/file_downloaded"
$MendeleyDest = Join-Path $RepoRoot "data\raw\mendeley_bjcs3rsfph_v1_data.xlsx"

if (-not (Test-Path $MendeleyDest)) {
    try {
        Write-Host "Downloading Mendeley 10.17632/bjcs3rsfph.1..." -ForegroundColor Cyan
        Invoke-WebRequest -Uri $MendeleyUrl -OutFile $MendeleyDest -UseBasicParsing
    }
    catch {
        Write-Warning "Direct automated URL blocked or changed. Download 'data.xlsx' manually from https://data.mendeley.com/datasets/bjcs3rsfph and place it at: $MendeleyDest"
    }
}

# 2. Compute SHA-256 and file size for all files in data/raw/
Get-ChildItem -Path "data\raw" -File | ForEach-Object {
    $Hash = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash.ToLower()
    [PSCustomObject]@{
        FileName   = $_.Name
        SizeBytes  = $_.Length
        SHA256     = $Hash
        Modified   = $_.LastWriteTimeUtc.ToString("yyyy-MM-ddTHH:mm:ssZ")
    }
} | Format-Table -AutoSize