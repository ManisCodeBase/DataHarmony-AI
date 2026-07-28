# setup_venvs.ps1 — Create venv and install requirements for all 4 backends

$root = "C:\Mani\AI Projects\AgenticAI_With_MCP_for_Report_Generation\apps"
$backends = @("salesforce-backend", "sap-backend", "workday-backend", "jira-backend")

foreach ($backend in $backends) {
    $path = Join-Path $root $backend
    Write-Host "`n=== Setting up venv for $backend ===" -ForegroundColor Cyan

    # Create venv if it doesn't exist
    $venvPath = Join-Path $path ".venv"
    if (-not (Test-Path $venvPath)) {
        Write-Host "  Creating venv..." -ForegroundColor Yellow
        python -m venv "$venvPath"
    } else {
        Write-Host "  venv already exists, skipping creation." -ForegroundColor Green
    }

    # Install requirements
    $pip = Join-Path $venvPath "Scripts\pip.exe"
    $req = Join-Path $path "requirements.txt"
    Write-Host "  Installing requirements..." -ForegroundColor Yellow
    & $pip install -r $req --quiet
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Done: $backend" -ForegroundColor Green
    } else {
        Write-Host "  FAILED: $backend" -ForegroundColor Red
    }
}

Write-Host "`nAll venvs ready." -ForegroundColor Cyan
