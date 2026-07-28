# validate-spec.ps1
# Validates that a feature has all required spec-kit artifacts

param(
    [Parameter(Mandatory=$true)]
    [string]$FeatureId
)

$SpecsDir = Join-Path $PSScriptRoot "..\..\..\specs"
$FeatureDir = Join-Path $SpecsDir $FeatureId
$Errors = @()
$Warnings = @()

Write-Host "Validating feature: $FeatureId" -ForegroundColor Cyan
Write-Host "Location: $FeatureDir" -ForegroundColor Gray
Write-Host ""

# Check feature directory exists
if (-not (Test-Path $FeatureDir)) {
    Write-Host "ERROR: Feature directory not found: $FeatureDir" -ForegroundColor Red
    exit 1
}

# Required files
$RequiredFiles = @("spec.md", "plan.md", "tasks.md")

foreach ($File in $RequiredFiles) {
    $FilePath = Join-Path $FeatureDir $File
    if (Test-Path $FilePath) {
        $Content = Get-Content $FilePath -Raw
        
        # Check for placeholder content
        if ($Content -match '\{[^}]+\}') {
            $Warnings += "  $File contains unfilled placeholders"
        }
        
        # Check for empty sections
        if ($Content.Length -lt 500) {
            $Warnings += "  $File appears to be mostly template (< 500 chars)"
        }
        
        Write-Host "[OK] $File exists" -ForegroundColor Green
    } else {
        $Errors += "  $File is missing"
        Write-Host "[MISSING] $File" -ForegroundColor Red
    }
}

# Check for optional but recommended files
$RecommendedFiles = @("research.md", "data-model.md")
foreach ($File in $RecommendedFiles) {
    $FilePath = Join-Path $FeatureDir $File
    if (Test-Path $FilePath) {
        Write-Host "[OK] $File exists (optional)" -ForegroundColor Green
    } else {
        Write-Host "[--] $File not found (optional)" -ForegroundColor Gray
    }
}

# Check contracts directory
$ContractsDir = Join-Path $FeatureDir "contracts"
if (Test-Path $ContractsDir) {
    $ContractFiles = Get-ChildItem $ContractsDir -File
    if ($ContractFiles.Count -gt 0) {
        Write-Host "[OK] contracts/ contains $($ContractFiles.Count) file(s)" -ForegroundColor Green
    } else {
        Write-Host "[--] contracts/ is empty" -ForegroundColor Gray
    }
} else {
    Write-Host "[--] contracts/ directory not found" -ForegroundColor Gray
}

# Summary
Write-Host ""
Write-Host "=== Validation Summary ===" -ForegroundColor Cyan

if ($Errors.Count -gt 0) {
    Write-Host "ERRORS ($($Errors.Count)):" -ForegroundColor Red
    foreach ($Error in $Errors) {
        Write-Host $Error -ForegroundColor Red
    }
}

if ($Warnings.Count -gt 0) {
    Write-Host "WARNINGS ($($Warnings.Count)):" -ForegroundColor Yellow
    foreach ($Warning in $Warnings) {
        Write-Host $Warning -ForegroundColor Yellow
    }
}

if ($Errors.Count -eq 0 -and $Warnings.Count -eq 0) {
    Write-Host "All validations passed!" -ForegroundColor Green
    exit 0
} elseif ($Errors.Count -eq 0) {
    Write-Host "Validation passed with warnings" -ForegroundColor Yellow
    exit 0
} else {
    Write-Host "Validation failed" -ForegroundColor Red
    exit 1
}
