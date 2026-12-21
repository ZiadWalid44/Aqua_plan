# scripts/acquire_closure_sprint.ps1
$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path "$PSScriptRoot\..").Path
Set-Location $RepoRoot

$Folders = @(
    "data\raw\ds002_wra_1061",
    "data\raw\ds003_ceh_decentralised_uk",
    "data\raw\ds006_bristol_telemetry_eidc",
    "data\raw\ds007_wra_dbp_stage3",
    "data\raw\ds008_urban_energy_water_nexus",
    "data\external_sources\egypt_decree_182_2025",
    "data\external_sources\papers"
)
foreach ($f in $Folders) { New-Item -ItemType Directory -Path $f -Force | Out-Null }

function Safe-Download {
    param([string]$Url, [string]$OutFile, [string]$Label)
    if (Test-Path $OutFile) {
        Write-Host "[SKIP] Exists: $OutFile" -ForegroundColor DarkGray
        return
    }
    try {
        Write-Host "[GET]  $Label..." -ForegroundColor Cyan
        Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing -TimeoutSec 60
        Write-Host "[OK]   Saved $OutFile" -ForegroundColor Green
    }
    catch {
        Write-Warning "[FAIL] $Label ($Url): $_"
    }
}

# 1. DS-006 Bristol Long-Term Telemetry (NERC EIDC Open Government Licence)
Safe-Download -Url "https://data-package.ceh.ac.uk/data/d3daab67-dc02-43a0-82c0-afff709c43f4.zip" `
              -OutFile "data\raw\ds006_bristol_telemetry_eidc\d3daab67-dc02-43a0-82c0-afff709c43f4.zip" `
              -Label "DS-006 Bristol 34-Month UF Telemetry (EIDC)"

# 2. DS-008 Urban Energy-Water Nexus (CUAHSI HydroShare CC BY 4.0)
Safe-Download -Url "https://www.hydroshare.org/hsapi/resource/df04c29d0ff64de0ace2d29145dd7680/" `
              -OutFile "data\raw\ds008_urban_energy_water_nexus\urban_energy_water_nexus_hydroshare.zip" `
              -Label "DS-008 Urban Energy-Water Nexus (HydroShare)"

# 3. DS-009 Damietta 2024 Egyptian DWTP Study PDF
Safe-Download -Url "https://cat.journals.ekb.eg/article_400281_96fc0a5101f4608b1623bf1d06d97228.pdf" `
              -OutFile "data\external_sources\papers\ds009_damietta_2024_elemam.pdf" `
              -Label "DS-009 Damietta 2024 Study PDF"

# 4. Egyptian MoHP Decree 182/2025 Official Gazette PDF (Issue 156, 17 July 2025)
Safe-Download -Url "https://cdn.vetogate.com/UploadCache/libfiles/552/8/0x0o/542.pdf" `
              -OutFile "data\external_sources\egypt_decree_182_2025\egypt_decree_182_2025_gazette_156.pdf" `
              -Label "Egyptian Decree 182/2025 Official Gazette PDF"

# 5. Sand Filtration Engineering Reference PDF (Davies & Wheatley 2012)
Safe-Download -Url "https://iwaponline.com/wst/article-pdf/66/12/2779/62566/2779.pdf" `
              -OutFile "data\external_sources\papers\davies_wheatley_2012_rapid_gravity_filtration.pdf" `
              -Label "Sand Filtration Reference (Davies & Wheatley 2012)"

Write-Host "`n=== SHA-256 HASHES FOR ALL FILES IN data/raw/ AND data/external_sources/ ===" -ForegroundColor Yellow
Get-ChildItem -Path "data\raw", "data\external_sources" -File -Recurse | ForEach-Object {
    [PSCustomObject]@{
        Path      = $_.FullName.Substring($RepoRoot.Length + 1)
        SizeBytes = $_.Length
        SHA256    = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash.ToLower()
    }
} | Format-Table -AutoSize