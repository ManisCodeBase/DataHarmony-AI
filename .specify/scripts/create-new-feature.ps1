# create-new-feature.ps1
# Creates a new feature specification folder with all required files

param(
    [Parameter(Mandatory=$true)]
    [string]$FeatureNumber,
    
    [Parameter(Mandatory=$true)]
    [string]$FeatureName,
    
    [string]$FeatureSlug = ""
)

# Generate slug from name if not provided
if ([string]::IsNullOrEmpty($FeatureSlug)) {
    $FeatureSlug = $FeatureName.ToLower() -replace '[^a-z0-9]', '-' -replace '-+', '-' -replace '^-|-$', ''
}

$FeatureId = "$FeatureNumber-$FeatureSlug"
$SpecsDir = Join-Path $PSScriptRoot "..\..\..\specs"
$FeatureDir = Join-Path $SpecsDir $FeatureId
$TemplatesDir = Join-Path $PSScriptRoot "..\templates"

Write-Host "Creating feature: $FeatureId" -ForegroundColor Cyan

# Create feature directory
if (Test-Path $FeatureDir) {
    Write-Host "Feature directory already exists: $FeatureDir" -ForegroundColor Yellow
    exit 1
}

New-Item -ItemType Directory -Path $FeatureDir -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $FeatureDir "contracts") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $FeatureDir "checklists") -Force | Out-Null

# Get current date
$CurrentDate = Get-Date -Format "yyyy-MM-dd"

# Copy and customize spec template
$SpecTemplate = Get-Content (Join-Path $TemplatesDir "spec-template.md") -Raw
$SpecTemplate = $SpecTemplate -replace '\{Feature Name\}', $FeatureName
$SpecTemplate = $SpecTemplate -replace '\{NNN\}', $FeatureNumber
$SpecTemplate = $SpecTemplate -replace '\{feature-slug\}', $FeatureSlug
$SpecTemplate = $SpecTemplate -replace '\{YYYY-MM-DD\}', $CurrentDate
Set-Content -Path (Join-Path $FeatureDir "spec.md") -Value $SpecTemplate

# Copy and customize plan template
$PlanTemplate = Get-Content (Join-Path $TemplatesDir "plan-template.md") -Raw
$PlanTemplate = $PlanTemplate -replace '\{Feature Name\}', $FeatureName
$PlanTemplate = $PlanTemplate -replace '\{NNN\}', $FeatureNumber
$PlanTemplate = $PlanTemplate -replace '\{feature-slug\}', $FeatureSlug
$PlanTemplate = $PlanTemplate -replace '\{YYYY-MM-DD\}', $CurrentDate
Set-Content -Path (Join-Path $FeatureDir "plan.md") -Value $PlanTemplate

# Copy and customize tasks template
$TasksTemplate = Get-Content (Join-Path $TemplatesDir "tasks-template.md") -Raw
$TasksTemplate = $TasksTemplate -replace '\{Feature Name\}', $FeatureName
$TasksTemplate = $TasksTemplate -replace '\{NNN\}', $FeatureNumber
$TasksTemplate = $TasksTemplate -replace '\{feature-slug\}', $FeatureSlug
$TasksTemplate = $TasksTemplate -replace '\{YYYY-MM-DD\}', $CurrentDate
Set-Content -Path (Join-Path $FeatureDir "tasks.md") -Value $TasksTemplate

Write-Host "Feature created successfully!" -ForegroundColor Green
Write-Host "  Location: $FeatureDir" -ForegroundColor Gray
Write-Host "  Files created:" -ForegroundColor Gray
Write-Host "    - spec.md" -ForegroundColor Gray
Write-Host "    - plan.md" -ForegroundColor Gray
Write-Host "    - tasks.md" -ForegroundColor Gray
Write-Host "    - contracts/ (empty)" -ForegroundColor Gray
Write-Host "    - checklists/ (empty)" -ForegroundColor Gray

Write-Host "`nNext steps:" -ForegroundColor Cyan
Write-Host "  1. Run /speckit.specify to populate spec.md" -ForegroundColor Gray
Write-Host "  2. Run /speckit.clarify to resolve ambiguities" -ForegroundColor Gray
Write-Host "  3. Run /speckit.plan to create technical plan" -ForegroundColor Gray
Write-Host "  4. Run /speckit.tasks to generate task breakdown" -ForegroundColor Gray
Write-Host "  5. Run /speckit.implement to execute tasks" -ForegroundColor Gray
