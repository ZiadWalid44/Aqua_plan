# scripts/acquire_portfolio_sprint.ps1
# Downloads open-access Zenodo records (DS-004, DS-005) via Zenodo API into data/raw/
# and verifies SHA-256 checksums for all acquired portfolio files without altering originals.
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $RepoRoot

New-Item -ItemType Directory -Path "data\raw\ds004_moringa_zenodo_21652410" -Force | Out-Null
New-Item -ItemType Directory -Path "data\raw\ds005_baghdad_zenodo_22817262" -Force | Out-Null
New-Item -ItemType Directory -Path "data\raw\ds002_wra_1061" -Force | Out-Null
New-Item -ItemType Directory -Path "data\raw\ds003_ceh_decentralised_uk" -Force | Out-Null

function Download-ZenodoRecord {
    param([string]$RecordId, [string]$DestDir)
    $ApiUrl = "https://zenodo.org/api/records/$RecordId"
    Write-Host "Querying Zenodo API for record $RecordId..." -ForegroundColor Cyan
    try {
        $Meta = Invoke-RestMethod -Uri $ApiUrl -Method Get
        foreach ($FileObj in $Meta.files) {
            $FileName = $FileObj.key
            $FileUrl  = $FileObj.links.self
            $OutPath  = Join-Path $DestDir $FileName
            if (-not (Test-Path $OutPath)) {
                Write-Host "  Downloading $FileName ($($FileObj.size) bytes)..." -ForegroundColor Yellow
                Invoke-WebRequest -Uri $FileUrl -OutFile $OutPath -UseBasicParsing
            } else {
                Write-Host "  Preserving existing file: $FileName" -ForegroundColor DarkGray
            }
        }
    }
    catch {
        Write-Warning "Failed to download Zenodo record $RecordId : $_"
    }
}

# Download DS-004 (Zenodo 21652410) and DS-005 (Zenodo 22817262)
Download-ZenodoRecord -RecordId "21652410" -DestDir "data\raw\ds004_moringa_zenodo_21652410"
Download-ZenodoRecord -RecordId "22817262" -DestDir "data\raw\ds005_baghdad_zenodo_22817262"

Write-Host "`nNote on DS-002 (WRA 1061) & DS-003 (UK CEH EIDC):" -ForegroundColor Magenta
Write-Host " - DS-002: Download files from https://researchdata.edu.au/water-research-australia-test-data/561170 (or handle 11541.1/42e7ee0094f244579b7c2960a546513d) into data\raw\ds002_wra_1061\"
Write-Host " - DS-003: Download ZIP (requires free EIDC login) from https://catalogue.ceh.ac.uk/documents/98148025-e8ef-40f9-907e-dae8b28106d2 into data\raw\ds003_ceh_decentralised_uk\"

# Compute SHA-256 inventory across all files in data/raw/
Write-Host "`n=== CURRENT data/raw/ INVENTORY & SHA-256 CHECKSUMS ===" -ForegroundColor Green
Get-ChildItem -Path "data\raw" -File -Recurse | ForEach-Object {
    $Hash = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash.ToLower()
    [PSCustomObject]@{
        RelativePath = $_.FullName.Substring($RepoRoot.Length + 1)
        SizeBytes    = $_.Length
        SHA256       = $Hash
    }
} | Format-Table -AutoSize