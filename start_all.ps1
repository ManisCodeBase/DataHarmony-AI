# =============================================================================
# start_all.ps1 - DataHarmony-AI Startup Orchestrator
# =============================================================================
#
# Orchestrates full system startup: Database -> Backends -> MCP -> Hub -> Frontends
# Part of DataHarmony-AI: Enterprise CRUD Platform with Agentic Intelligence
#   Frontends 3000-3004    hub | salesforce | sap | workday | jira
#   MCP Servers 4000-4003   salesforce | sap | workday | jira  (local = stdio)
#   Backends   5000-5004   hub | salesforce | sap | workday | jira
#   PostgreSQL 5432         (must be running before this script)
#
# Usage
# -----
#   .\start_all.ps1               - start everything + open browser tabs
#   .\start_all.ps1 -SkipBrowser  - start everything without opening browsers
#   .\start_all.ps1 -BackendsOnly - only start backends + MCP + hub (no frontends)
#   .\start_all.ps1 -OpenInspector - additionally launch MCP Inspector
#
# Pre-requisites
# --------------
#   1. PostgreSQL running on port 5432  (run setup_db.py once if tables missing)
#   2. All backend venvs created        (run .\setup_venvs.ps1 once)
#   3. Frontend node_modules installed  (run npm install in each frontend once)
#   4. hub-backend/.env has OPENAI_API_KEY set
# =============================================================================

param(
    [switch]$SkipBrowser,
    [switch]$BackendsOnly,
    [switch]$OpenInspector
)

$ErrorActionPreference = "Continue"
$root = $PSScriptRoot

# -- Color helpers ------------------------------------------------------------
function Write-Header($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }
function Write-OK($msg)     { Write-Host "  [OK] $msg" -ForegroundColor Green }
function Write-Warn($msg)   { Write-Host "  [WARN] $msg" -ForegroundColor Yellow }
function Write-Fail($msg)   { Write-Host "  [FAIL] $msg" -ForegroundColor Red }

# -- Launch helper: opens a new PowerShell window -----------------------------
function Start-ServiceWindow($label, $command) {
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $command -WindowStyle Normal
    Write-OK "Launched: $label"
}

function Test-PortOpen($port) {
    $conn = Test-NetConnection -ComputerName localhost -Port $port -WarningAction SilentlyContinue -ErrorAction SilentlyContinue
    return [bool]($conn -and $conn.TcpTestSucceeded)
}

function Start-ServiceIfPortFree($label, $port, $command) {
    if (Test-PortOpen $port) {
        Write-Warn "$label already running on :$port - skipping launch"
        return
    }
    Start-ServiceWindow $label $command
}

# -- Port check helper --------------------------------------------------------
function Wait-Port($port, $label, $seconds = 20) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        $conn = Test-NetConnection -ComputerName localhost -Port $port -WarningAction SilentlyContinue -ErrorAction SilentlyContinue
        if ($conn.TcpTestSucceeded) { Write-OK "$label is up on :$port"; return $true }
        Start-Sleep -Milliseconds 500
    }
    Write-Warn "$label did not respond on :$port within ${seconds}s"
    return $false
}

# =============================================================================
# PRE-FLIGHT: PostgreSQL
# =============================================================================
Write-Header "Pre-flight: PostgreSQL :5432"
$pg = Test-NetConnection -ComputerName localhost -Port 5432 -WarningAction SilentlyContinue
if (-not $pg.TcpTestSucceeded) {
    Write-Fail "PostgreSQL is NOT running on port 5432. Start PostgreSQL first, then re-run this script."
    exit 1
}
Write-OK "PostgreSQL is running on :5432"

# =============================================================================
# TIER 1 - Enterprise Backends (:5001 - :5004)
# =============================================================================
Write-Header "Tier 1 - Enterprise Backends"

Start-ServiceIfPortFree "Salesforce Backend :5001" 5001 `
    "Set-Location '$root\apps\salesforce-backend'; & '.\.venv\Scripts\python.exe' -m uvicorn main:app --port 5001 --reload"

Start-ServiceIfPortFree "SAP Backend :5002" 5002 `
    "Set-Location '$root\apps\sap-backend'; & '.\.venv\Scripts\python.exe' -m uvicorn main:app --port 5002 --reload"

Start-ServiceIfPortFree "Workday Backend :5003" 5003 `
    "Set-Location '$root\apps\workday-backend'; & '.\.venv\Scripts\python.exe' -m uvicorn main:app --port 5003 --reload"

Start-ServiceIfPortFree "Jira Backend :5004" 5004 `
    "Set-Location '$root\apps\jira-backend'; & '.\.venv\Scripts\python.exe' -m uvicorn main:app --port 5004 --reload"

Write-Host "  Waiting for enterprise backends..." -ForegroundColor Gray
Start-Sleep -Seconds 6

foreach ($p in @(5001, 5002, 5003, 5004)) {
    Wait-Port $p "Backend :$p" 15 | Out-Null
}

# =============================================================================
# TIER 2 - MCP Servers (:4000 - :4003)
# =============================================================================
Write-Header "Tier 2 - MCP Servers"

$env:PYTHONPATH = $root

foreach ($s in @(
    @{ label="Salesforce MCP :4000"; module="mcp_servers.salesforce.server"; port="4000" },
    @{ label="SAP MCP :4001";        module="mcp_servers.sap.server";        port="4001" },
    @{ label="Workday MCP :4002";    module="mcp_servers.workday.server";    port="4002" },
    @{ label="Jira MCP :4003";       module="mcp_servers.jira.server";       port="4003" }
)) {
    Start-ServiceIfPortFree $s.label ([int]$s.port) `
        "Set-Location '$root'; `$env:PYTHONPATH='$root'; `$env:MCP_PORT='$($s.port)'; & '$root\apps\hub-backend\.venv\Scripts\python.exe' -m $($s.module)"
    Start-Sleep -Milliseconds 300
}

Write-Host "  Waiting for MCP servers..." -ForegroundColor Gray
Start-Sleep -Seconds 8

foreach ($p in @(4000, 4001, 4002, 4003)) {
    Wait-Port $p "MCP :$p" 15 | Out-Null
}

# =============================================================================
# TIER 3 - Hub Backend (:5000)
# =============================================================================
Write-Header "Tier 3 - Hub Backend"

Start-ServiceIfPortFree "Hub Backend :5000" 5000 `
    "Set-Location '$root\apps\hub-backend'; & '.venv\Scripts\python.exe' run_hub.py"

Write-Host "  Waiting for hub-backend (LangGraph + MCP init ~40-50s)..." -ForegroundColor Gray
Wait-Port 5000 "Hub Backend :5000" 60 | Out-Null

# =============================================================================
# TIER 4 - Frontends (:3000 - :3004) - skipped when -BackendsOnly
# =============================================================================
if (-not $BackendsOnly) {
    Write-Header "Tier 4 - Frontend Apps"

    Start-ServiceIfPortFree "Hub Frontend :3000" 3000 `
        "Set-Location '$root\apps\hub-frontend'; npm run dev"

    Start-ServiceIfPortFree "Salesforce Frontend :3001" 3001 `
        "Set-Location '$root\apps\salesforce-frontend'; npm run dev"

    Start-ServiceIfPortFree "SAP Frontend :3002" 3002 `
        "Set-Location '$root\apps\sap-frontend'; npm run dev"

    Start-ServiceIfPortFree "Workday Frontend :3003" 3003 `
        "Set-Location '$root\apps\workday-frontend'; npm run dev"

    Start-ServiceIfPortFree "Jira Frontend :3004" 3004 `
        "Set-Location '$root\apps\jira-frontend'; npm run dev"

    Write-Host "  Waiting for frontends..." -ForegroundColor Gray
    Start-Sleep -Seconds 8
}

# =============================================================================
# HEALTH CHECK
# =============================================================================
Write-Header "Health Checks"

$checks = @(
    @{ url="http://localhost:5001/api/health"; label="Salesforce Backend" },
    @{ url="http://localhost:5002/api/health"; label="SAP Backend"        },
    @{ url="http://localhost:5003/api/health"; label="Workday Backend"    },
    @{ url="http://localhost:5004/api/health"; label="Jira Backend"       },
    @{ url="http://localhost:5000/api/health"; label="Hub Backend"        }
)

foreach ($c in $checks) {
    try {
        $r = Invoke-RestMethod $c.url -TimeoutSec 8 -ErrorAction Stop
        Write-OK "$($c.label): $($r.status)"
    } catch {
        Write-Warn "$($c.label): no response yet (may still be starting)"
    }
}

# =============================================================================
# MCP INSPECTOR (optional)
# =============================================================================
if ($OpenInspector) {
    Write-Header "MCP Inspector"
    Start-ServiceWindow "MCP Inspector" "npx @modelcontextprotocol/inspector"
    Write-OK "MCP Inspector launching (check the new window for the local URL)"
    Write-Host "  Connect to servers at:"
    Write-Host "    Salesforce : http://localhost:4000/sse" -ForegroundColor DarkCyan
    Write-Host "    SAP        : http://localhost:4001/sse" -ForegroundColor DarkCyan
    Write-Host "    Workday    : http://localhost:4002/sse" -ForegroundColor DarkCyan
    Write-Host "    Jira       : http://localhost:4003/sse" -ForegroundColor DarkCyan
}

# =============================================================================
# OPEN BROWSER TABS - skipped when -SkipBrowser
# =============================================================================
if (-not $SkipBrowser) {
    Write-Header "Opening Browser Tabs"
    Start-Sleep -Seconds 3

    # Exactly 5 frontend tabs
    $frontendTabs = @(
        "http://localhost:3000",  # Hub Frontend
        "http://localhost:3001",  # Salesforce Frontend
        "http://localhost:3002",  # SAP Frontend
        "http://localhost:3003",  # Workday Frontend
        "http://localhost:3004"   # Jira Frontend
    )

    # Exactly 5 backend FastAPI docs tabs
    $docsTabs = @(
        "http://localhost:5000/docs",  # Hub Backend docs
        "http://localhost:5001/docs",  # Salesforce Backend docs
        "http://localhost:5002/docs",  # SAP Backend docs
        "http://localhost:5003/docs",  # Workday Backend docs
        "http://localhost:5004/docs"   # Jira Backend docs
    )

    foreach ($url in ($frontendTabs + $docsTabs)) {
        Start-Process $url
        Start-Sleep -Milliseconds 400
    }

    Write-OK "Opened $($frontendTabs.Count) frontend tabs and $($docsTabs.Count) backend docs tabs"
}

# =============================================================================
# SUMMARY
# =============================================================================
Write-Header "System Ready"
Write-Host ""
Write-Host "  PORT SCHEME" -ForegroundColor White
Write-Host "  ----------------------------------------------" -ForegroundColor DarkGray
Write-Host "  Frontends   3000  Hub Dashboard (main UI)" -ForegroundColor Green
Write-Host "              3001  Salesforce CRM" -ForegroundColor Green
Write-Host "              3002  SAP ERP" -ForegroundColor Green
Write-Host "              3003  Workday HRM" -ForegroundColor Green
Write-Host "              3004  Jira PM" -ForegroundColor Green
Write-Host ""
Write-Host "  MCP Servers 4000  Salesforce MCP  (/sse)" -ForegroundColor Cyan
Write-Host "              4001  SAP MCP  (/sse)" -ForegroundColor Cyan
Write-Host "              4002  Workday MCP  (/sse)" -ForegroundColor Cyan
Write-Host "              4003  Jira MCP  (/sse)" -ForegroundColor Cyan
Write-Host "              stdio Local MCP  (subprocess)" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Backends    5000  Hub Backend  (/docs)" -ForegroundColor Yellow
Write-Host "              5001  Salesforce Backend  (/docs)" -ForegroundColor Yellow
Write-Host "              5002  SAP Backend  (/docs)" -ForegroundColor Yellow
Write-Host "              5003  Workday Backend  (/docs)" -ForegroundColor Yellow
Write-Host "              5004  Jira Backend  (/docs)" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Database    5432  PostgreSQL (mcp_demo)" -ForegroundColor Magenta
Write-Host ""
$hubEnvPath = Join-Path $root "apps\hub-backend\.env"
$hubMode = "unknown"
if (Test-Path $hubEnvPath) {
    $hubModeLine = Get-Content $hubEnvPath | Select-String '^HUB_MODE\s*='
    if ($hubModeLine) {
        $hubMode = (($hubModeLine.Line -split '=', 2)[1]).Trim()
    }
}
Write-Host "  HUB_MODE: $hubMode" -ForegroundColor White
Write-Host ""
Write-Host "  To stop all services, close the individual PowerShell windows" -ForegroundColor DarkGray
Write-Host "  or run:  Get-Process python,node | Stop-Process -Force" -ForegroundColor DarkGray
Write-Host ""
