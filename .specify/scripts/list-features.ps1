# list-features.ps1
# Lists all features and their current status

$SpecsDir = Join-Path $PSScriptRoot "..\..\..\specs"

Write-Host "=== Spec-Kit Features ===" -ForegroundColor Cyan
Write-Host "Location: $SpecsDir" -ForegroundColor Gray
Write-Host ""

if (-not (Test-Path $SpecsDir)) {
    Write-Host "No specs directory found. Run create-new-feature.ps1 to create your first feature." -ForegroundColor Yellow
    exit 0
}

$Features = Get-ChildItem $SpecsDir -Directory | Sort-Object Name

if ($Features.Count -eq 0) {
    Write-Host "No features found. Run create-new-feature.ps1 to create your first feature." -ForegroundColor Yellow
    exit 0
}

Write-Host ("| {0,-30} | {1,-8} | {2,-8} | {3,-8} | {4,-10} |" -f "Feature ID", "spec.md", "plan.md", "tasks.md", "Status")
Write-Host ("|{0}|{1}|{2}|{3}|{4}|" -f ("-" * 32), ("-" * 10), ("-" * 10), ("-" * 10), ("-" * 12))

foreach ($Feature in $Features) {
    $FeatureId = $Feature.Name
    $FeatureDir = $Feature.FullName
    
    # Check for required files
    $HasSpec = Test-Path (Join-Path $FeatureDir "spec.md")
    $HasPlan = Test-Path (Join-Path $FeatureDir "plan.md")
    $HasTasks = Test-Path (Join-Path $FeatureDir "tasks.md")
    
    # Determine status
    $Status = "PENDING"
    if ($HasSpec) { $Status = "SPEC" }
    if ($HasSpec -and $HasPlan) { $Status = "PLAN" }
    if ($HasSpec -and $HasPlan -and $HasTasks) { $Status = "TASKS" }
    
    # Check tasks.md for completion status
    if ($HasTasks) {
        $TasksContent = Get-Content (Join-Path $FeatureDir "tasks.md") -Raw
        if ($TasksContent -match '\[DONE\]') {
            $Status = "DONE"
        } elseif ($TasksContent -match '\[IN PROGRESS\]') {
            $Status = "IMPLEMENT"
        }
    }
    
    $SpecIcon = if ($HasSpec) { "[OK]" } else { "[--]" }
    $PlanIcon = if ($HasPlan) { "[OK]" } else { "[--]" }
    $TasksIcon = if ($HasTasks) { "[OK]" } else { "[--]" }
    
    $StatusColor = switch ($Status) {
        "DONE" { "Green" }
        "IMPLEMENT" { "Cyan" }
        "TASKS" { "Yellow" }
        "PLAN" { "Yellow" }
        "SPEC" { "Gray" }
        default { "Gray" }
    }
    
    Write-Host ("| {0,-30} | {1,-8} | {2,-8} | {3,-8} | " -f $FeatureId, $SpecIcon, $PlanIcon, $TasksIcon) -NoNewline
    Write-Host ("{0,-10}" -f $Status) -ForegroundColor $StatusColor -NoNewline
    Write-Host " |"
}

Write-Host ""
Write-Host "Total Features: $($Features.Count)" -ForegroundColor Gray
