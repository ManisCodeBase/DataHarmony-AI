# start_mcp_servers.ps1
# =====================
# Starts the 4 SSE MCP servers in separate PowerShell windows.
# Run from the project root:
#   .\start_mcp_servers.ps1
#
# Pre-requisites:
#   pip install fastmcp pydantic-settings httpx opentelemetry-api opentelemetry-sdk

$root = $PSScriptRoot
$env:PYTHONPATH = $root

$servers = @(
    @{ name = "Salesforce MCP (:4000)"; module = "mcp_servers.salesforce.server"; port = "4000" },
    @{ name = "SAP MCP (:4001)";        module = "mcp_servers.sap.server";        port = "4001" },
    @{ name = "Workday MCP (:4002)";    module = "mcp_servers.workday.server";    port = "4002" },
    @{ name = "Jira MCP (:4003)";       module = "mcp_servers.jira.server";       port = "4003" }
)

foreach ($s in $servers) {
    $cmd = "Set-Location '$root'; `$env:PYTHONPATH='$root'; `$env:MCP_PORT='$($s.port)'; python -m $($s.module)"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd `
        -WindowStyle Normal
    Write-Host "Started: $($s.name)"
    Start-Sleep -Milliseconds 500
}

Write-Host ""
Write-Host "All 4 SSE servers launched in separate windows."
Write-Host ""
Write-Host "Connect MCP Inspector (browser UI):"
Write-Host "  npx @modelcontextprotocol/inspector"
Write-Host ""
Write-Host "Or verify with Python:"
Write-Host "  python verify_mcp_servers.py --all"
Write-Host ""
Write-Host "Server URLs:"
Write-Host "  Salesforce : http://localhost:4000/mcp"
Write-Host "  SAP        : http://localhost:4001/mcp"
Write-Host "  Workday    : http://localhost:4002/mcp"
Write-Host "  Jira       : http://localhost:4003/mcp"
