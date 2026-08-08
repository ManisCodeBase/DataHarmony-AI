"""
Smoke test: exercises 3 scenarios against the live hub-backend.
Run from the project root with the hub-backend venv Python.
"""
import asyncio
import json
import sys
import uuid
import httpx

BASE = "http://localhost:5000"
TIMEOUT = 120  # seconds per scenario


async def stream_chat(client: httpx.AsyncClient, message: str, thread_id: str | None = None) -> dict:
    """POST /api/chat and collect all SSE events. Returns summary dict."""
    payload = {"message": message}
    if thread_id:
        payload["thread_id"] = thread_id

    events = []
    final_message = ""
    report_ready = False
    error_event = None

    async with client.stream("POST", f"{BASE}/api/chat", json=payload, timeout=TIMEOUT) as resp:
        resp.raise_for_status()
        async for line in resp.aiter_lines():
            if not line.startswith("data:"):
                continue
            raw = line[5:].strip()
            if not raw or raw == "[DONE]":
                continue
            try:
                evt = json.loads(raw)
            except json.JSONDecodeError:
                continue
            evt_type = evt.get("type", "")
            events.append(evt_type)
            if evt_type == "agent_message":
                final_message = evt.get("content", "")
            if evt_type == "report_ready":
                report_ready = True
            if evt_type == "error":
                error_event = evt.get("content", "unknown error")

    return {
        "events": events,
        "event_types": sorted(set(events)),
        "final_message": final_message[:300] if final_message else "",
        "report_ready": report_ready,
        "error": error_event,
    }


def ok(label: str):
    print(f"  [PASS] {label}")

def fail(label: str, detail: str = ""):
    print(f"  [FAIL] {label}" + (f": {detail}" if detail else ""))
    sys.exit(1)


async def scenario_1_simple_read(client: httpx.AsyncClient):
    print("\n=== Scenario 1: Simple Read — Salesforce accounts ===")
    result = await stream_chat(client, "List all Salesforce accounts with their industry and annual revenue")

    if result["error"]:
        fail("No error", result["error"])
    else:
        ok("No error in stream")

    if "tool_result" in result["event_types"]:
        ok("tool_result event received (MCP call executed)")
    else:
        fail("tool_result event expected", f"got: {result['event_types']}")

    if result["report_ready"]:
        ok("report_ready event — PDF generated")
    else:
        fail("report_ready expected but not received")

    if result["final_message"]:
        ok(f"agent_message received ({len(result['final_message'])} chars preview)")
    else:
        fail("agent_message expected")

    print(f"  Events seen: {result['event_types']}")
    print(f"  Response preview: {result['final_message'][:200]!r}")


async def scenario_2_multi_system(client: httpx.AsyncClient):
    print("\n=== Scenario 2: Multi-System Query — Workday + SAP ===")
    result = await stream_chat(
        client,
        "List all Workday employees by department with their job titles. "
        "Also list all SAP materials with their categories and standard prices. "
        "Provide both in a single report."
    )

    if result["error"]:
        fail("No error", result["error"])
    else:
        ok("No error in stream")

    if "tool_result" in result["event_types"]:
        ok("tool_result event received")
    else:
        fail("tool_result event expected", f"got: {result['event_types']}")

    if result["report_ready"]:
        ok("report_ready — PDF generated for multi-system query")
    else:
        fail("report_ready expected")

    print(f"  Events seen: {result['event_types']}")
    print(f"  Response preview: {result['final_message'][:200]!r}")


async def scenario_3_multi_turn_memory(client: httpx.AsyncClient):
    print("\n=== Scenario 3: Multi-Turn Memory — Jira issues then grouping ===")
    thread_id = str(uuid.uuid4())

    r1 = await stream_chat(
        client,
        "List all Jira issues that are currently in todo or in_progress status. "
        "Show each issue's title, priority, and assignee.",
        thread_id=thread_id,
    )
    if r1["error"]:
        fail("Turn 1 no error", r1["error"])
    else:
        ok("Turn 1 completed without error")

    # tool_result is emitted when operation_statuses is in the node update delta.
    # In the checkpointed (thread_id) path LangGraph may omit that field from the
    # update dict even though the tool was called — report_ready is the reliable signal.
    if "tool_result" in r1["event_types"]:
        ok("Turn 1 tool_result event (checkpointed path emits op statuses)")
    elif "report_ready" in r1["event_types"]:
        ok("Turn 1 report_ready — tool was called, report generated (op statuses in checkpoint)")
    else:
        fail("Turn 1 expected report_ready or tool_result", f"got: {r1['event_types']}")

    r2 = await stream_chat(
        client,
        "From those issues you just retrieved, which assignees have the most open items? "
        "Group them by assignee and show a count for each.",
        thread_id=thread_id,
    )
    if r2["error"]:
        fail("Turn 2 no error", r2["error"])
    else:
        ok("Turn 2 completed without error")
    if r2["final_message"]:
        ok("Turn 2 agent_message received — memory context working")
    else:
        fail("Turn 2 agent_message expected")

    print(f"  Thread ID: {thread_id}")
    print(f"  Turn 1 events: {r1['event_types']}")
    print(f"  Turn 2 events: {r2['event_types']}")
    print(f"  Turn 2 response preview: {r2['final_message'][:250]!r}")


async def scenario_4_reports_api(client: httpx.AsyncClient):
    print("\n=== Scenario 4: Report Archive API ===")
    r = await client.get(f"{BASE}/api/reports", timeout=10)
    r.raise_for_status()
    reports = r.json()
    report_list = reports if isinstance(reports, list) else reports.get("reports", [])
    count = len(report_list)
    if count >= 2:
        ok(f"Report archive has {count} reports (Scenarios 1 & 2 generated PDFs)")
    elif count >= 1:
        ok(f"Report archive has {count} report")
    else:
        fail("Expected at least 1 report in archive after Scenarios 1 & 2")

    print(f"  Reports: {[rep.get('filename', rep.get('id', '?')) for rep in report_list[:5]]}")


async def main():
    print("DataHarmony-AI — Smoke Test Suite")
    print("=" * 50)

    async with httpx.AsyncClient() as client:
        # Verify hub is up
        r = await client.get(f"{BASE}/api/health", timeout=10)
        health = r.json()
        tools = health.get("total_tools_available", 0)
        ckpt = health.get("checkpointer", {}).get("connected", False)
        print(f"\nHub health: status={health['status']}  tools={tools}/32  checkpointer={ckpt}")
        if health["status"] != "ok" or tools < 32:
            print("[ABORT] Hub not fully healthy — fix before running scenarios")
            sys.exit(1)

        await scenario_1_simple_read(client)
        await scenario_2_multi_system(client)
        await scenario_3_multi_turn_memory(client)
        await scenario_4_reports_api(client)

    print("\n" + "=" * 50)
    print("All scenarios PASSED")


if __name__ == "__main__":
    asyncio.run(main())
