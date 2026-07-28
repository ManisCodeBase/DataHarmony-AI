"""
verify_mcp_servers.py
=====================
Run this script to confirm all MCP servers are working.

Usage (choose one):
  1. Test a specific server that is already running:
       python verify_mcp_servers.py --server sap --url http://localhost:4001/mcp

  2. Spin up a server in-process and test it immediately (no external server needed):
       python verify_mcp_servers.py --server sap --in-process

  3. Test ALL servers in-process:
       python verify_mcp_servers.py --all

Dependencies: pip install fastmcp opentelemetry-api opentelemetry-sdk
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import os

# Make sure project root is on PYTHONPATH so relative imports resolve
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastmcp import FastMCP, Client

SERVERS = {
    "local": {
        "module": "mcp_servers.local.tools",
        "name": "local-mcp-server",
        "expected_tools": 5,
        "ping_tool": "local__ping",
    },
    "salesforce": {
        "module": "mcp_servers.salesforce.tools",
        "name": "salesforce-mcp-server",
        "expected_tools": 7,
        "ping_tool": "salesforce__ping",
    },
    "sap": {
        "module": "mcp_servers.sap.tools",
        "name": "sap-mcp-server",
        "expected_tools": 7,
        "ping_tool": "sap__ping",
    },
    "workday": {
        "module": "mcp_servers.workday.tools",
        "name": "workday-mcp-server",
        "expected_tools": 6,
        "ping_tool": "workday__ping",
    },
    "jira": {
        "module": "mcp_servers.jira.tools",
        "name": "jira-mcp-server",
        "expected_tools": 7,
        "ping_tool": "jira__ping",
    },
}


def build_mcp(server_key: str) -> FastMCP:
    """Build a FastMCP instance for the given server key (in-process)."""
    import importlib
    cfg = SERVERS[server_key]
    tools_module = importlib.import_module(cfg["module"])
    mcp = FastMCP(name=cfg["name"])
    tools_module.register_tools(mcp)
    return mcp


async def test_in_process(server_key: str) -> bool:
    """Build the server in-process, connect a Client to it, run checks."""
    cfg = SERVERS[server_key]
    mcp = build_mcp(server_key)
    print(f"\n{'='*60}")
    print(f"  Server : {server_key}")
    print(f"  Mode   : in-process")
    print(f"{'='*60}")

    async with Client(mcp) as client:
        tools = await client.list_tools()
        tool_names = [t.name for t in tools]

        print(f"  Tools found ({len(tool_names)}):")
        for name in sorted(tool_names):
            print(f"    - {name}")

        expected = cfg["expected_tools"]
        count_ok = len(tool_names) == expected
        print(f"\n  Tool count : {len(tool_names)} / {expected}  {'PASS' if count_ok else 'MISMATCH'}")

        # Call the ping tool (no backend required)
        ping_name = cfg["ping_tool"]
        result = await client.call_tool(ping_name, {})
        print(f"  Ping tool  : {ping_name} -> {result}")
        ping_ok = True  # ping never calls the backend

    return count_ok and ping_ok


async def test_remote(server_key: str, url: str) -> bool:
    """Connect to an already-running SSE/HTTP server and run checks."""
    cfg = SERVERS[server_key]
    print(f"\n{'='*60}")
    print(f"  Server : {server_key}")
    print(f"  URL    : {url}")
    print(f"{'='*60}")

    async with Client(url) as client:
        tools = await client.list_tools()
        tool_names = [t.name for t in tools]

        print(f"  Tools found ({len(tool_names)}):")
        for name in sorted(tool_names):
            print(f"    - {name}")

        expected = cfg["expected_tools"]
        count_ok = len(tool_names) == expected
        print(f"\n  Tool count : {len(tool_names)} / {expected}  {'PASS' if count_ok else 'MISMATCH'}")

        ping_name = cfg["ping_tool"]
        result = await client.call_tool(ping_name, {})
        print(f"  Ping tool  : {ping_name} -> {result}")

    return count_ok


async def main(args: argparse.Namespace) -> None:
    results: dict[str, bool] = {}

    if args.all:
        for key in SERVERS:
            try:
                ok = await test_in_process(key)
                results[key] = ok
            except Exception as exc:
                print(f"  ERROR: {exc}")
                results[key] = False
    elif args.server and args.url:
        results[args.server] = await test_remote(args.server, args.url)
    elif args.server:
        results[args.server] = await test_in_process(args.server)
    else:
        print("Use --all, --server <name>, or --server <name> --url <url>")
        return

    print(f"\n{'='*60}")
    print("  SUMMARY")
    print(f"{'='*60}")
    all_ok = True
    for key, ok in results.items():
        status = "PASS" if ok else "FAIL"
        print(f"  {key:<15} {status}")
        if not ok:
            all_ok = False
    print(f"\n  Overall: {'ALL PASSED' if all_ok else 'SOME FAILED'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify MCP servers")
    parser.add_argument("--server", choices=list(SERVERS.keys()), help="Server to test")
    parser.add_argument("--url", help="URL of running server (e.g. http://localhost:4001/mcp)")
    parser.add_argument("--all", action="store_true", help="Test all servers in-process")
    args = parser.parse_args()
    asyncio.run(main(args))
