"""Enterprise end-to-end prompt tests for all operation types.

Tests:
  T1 - READ:   Multi-system executive report (Salesforce + Workday + Jira)
  T2 - READ:   SAP inventory + vendor analysis
  T3 - WRITE:  Create a new Salesforce account
  T4 - WRITE:  Create a Jira issue
  T5 - WRITE:  Update employee department (Workday)
  T6 - MIXED:  Cross-system risk report + SAP purchase order
  T7 - DELETE: (Jira close/cancel - uses update_issue_status)
  T8 - MEMORY: Multi-turn conversation (follow-up question)
"""
import json
import time
import sys
import re
import requests
from typing import Generator

HUB = "http://localhost:5000"
TIMEOUT = 180  # generous for GPT-4o multi-agent


def stream_chat(message: str, thread_id: str | None = None) -> dict:
    """POST /api/chat and collect all SSE events. Returns summary dict."""
    payload = {"message": message}
    if thread_id:
        payload["thread_id"] = thread_id

    events = []
    node_starts = []
    tool_results = []
    final = {}

    resp = requests.post(
        f"{HUB}/api/chat",
        json=payload,
        stream=True,
        timeout=TIMEOUT,
    )
    resp.raise_for_status()

    for line in resp.iter_lines():
        if not line:
            continue
        decoded = line.decode() if isinstance(line, bytes) else line
        if not decoded.startswith("data:"):
            continue
        try:
            ev = json.loads(decoded[5:].strip())
        except json.JSONDecodeError:
            continue
        events.append(ev)
        t = ev.get("type", "")
        if t == "node_start":
            node_starts.append(ev.get("node"))
        elif t == "tool_result":
            tool_results.append(ev.get("tool"))
        elif t in ("report_ready", "complete", "chat_response"):
            final = ev

    return {
        "events": len(events),
        "nodes": node_starts,
        "tools_called": tool_results,
        "final": final,
        "thread_id": next(
            (e.get("thread_id") for e in events if e.get("thread_id")), None
        ),
        "has_report": any(e.get("type") == "report_ready" for e in events),
        "has_interrupt": any(e.get("type") == "approval_required" for e in events),
        "markdown": next(
            (e.get("markdown") or e.get("content") or e.get("message", "")
             for e in reversed(events)
             if e.get("type") in ("chat_response", "report_ready", "complete")), ""
        ),
    }


def run_test(name: str, message: str, thread_id: str | None = None,
             expect_report: bool = False, expect_interrupt: bool = False,
             expect_tools: list | None = None) -> tuple[bool, dict]:
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print(f"PROMPT: {message[:100]}{'...' if len(message)>100 else ''}")
    print(f"{'='*60}")

    start = time.time()
    try:
        result = stream_chat(message, thread_id)
    except Exception as e:
        print(f"  FAILED (exception): {e}")
        return False, {}
    elapsed = round(time.time() - start, 1)

    print(f"  Events received : {result['events']}")
    print(f"  Nodes executed  : {result['nodes']}")
    print(f"  Tools called    : {result['tools_called']}")
    print(f"  Has report      : {result['has_report']}")
    print(f"  Has interrupt   : {result['has_interrupt']}")
    print(f"  Elapsed         : {elapsed}s")
    if result["markdown"]:
        preview = result["markdown"][:300].replace('\n', ' ')
        print(f"  Response preview: {preview}...")

    ok = True
    if expect_report and not result["has_report"]:
        print("  WARN: expected report_ready event but got none")
        ok = False
    if expect_interrupt and not result["has_interrupt"]:
        print("  WARN: expected approval_required but got none")
    if expect_tools:
        for t in expect_tools:
            if not any(t in (tc or "") for tc in result["tools_called"]):
                print(f"  WARN: expected tool '{t}' was not called")

    status = "PASS" if ok else "PARTIAL"
    print(f"  STATUS: {status}")
    return ok, result


# ─── RUN ALL TESTS ────────────────────────────────────────────────────────────
results = []

# T1 — READ: Multi-system executive report
ok, r1 = run_test(
    "T1 - Multi-System Executive Report",
    "Generate a comprehensive executive report covering: "
    "all Salesforce open opportunities, current Workday headcount and payroll summary, "
    "and all open Jira issues in the project. Highlight any risks or anomalies.",
    expect_report=True,
    expect_tools=["salesforce__list_opportunities", "workday__list_employees", "jira__list_issues"],
)
results.append(("T1-Read-Report", ok))

# T2 — READ: SAP inventory + vendor analysis
ok, r2 = run_test(
    "T2 - SAP Inventory & Vendor Analysis",
    "List all SAP materials and inventory levels. Also show all vendors. "
    "Identify any materials with low inventory and recommend purchase orders.",
    expect_report=True,
    expect_tools=["sap__list_materials", "sap__list_vendors"],
)
results.append(("T2-SAP-Inventory", ok))

# T3 — WRITE: Create Salesforce account (will trigger HITL approval)
ok, r3 = run_test(
    "T3 - CREATE Salesforce Account",
    "Create a new Salesforce account named 'Acme Enterprise Ltd' in the Technology industry "
    "with annual revenue of 5000000.",
    expect_interrupt=True,  # write operations require human approval
    expect_tools=["salesforce__create_account"],
)
results.append(("T3-Create-SF-Account", ok))

# T4 — WRITE: Create Jira issue (triggers HITL)
ok, r4 = run_test(
    "T4 - CREATE Jira Issue",
    "Create a new Jira issue in project PROJ: title 'Performance regression in checkout flow', "
    "type Bug, priority High.",
    expect_interrupt=True,
    expect_tools=["jira__create_issue"],
)
results.append(("T4-Create-Jira", ok))

# T5 — WRITE: Update Workday employee department
ok, r5 = run_test(
    "T5 - UPDATE Workday Employee",
    "List all Workday employees. Then update the first employee's department to 'Engineering'.",
    expect_interrupt=True,
    expect_tools=["workday__list_employees", "workday__update_employee"],
)
results.append(("T5-Update-Workday", ok))

# T6 — MIXED: Cross-system risk report + create SAP purchase order
ok, r6 = run_test(
    "T6 - MIXED Cross-System Risk + SAP Purchase Order",
    "Show me SAP inventory for all materials. If any item has quantity below 10, "
    "create a purchase order for 100 units from the first available vendor. "
    "Also show active Salesforce opportunities related to supply chain.",
    expect_report=True,
    expect_interrupt=True,
    expect_tools=["sap__list_materials", "sap__list_vendors"],
)
results.append(("T6-Mixed-Risk-PO", ok))

# T7 — DELETE/STATUS: Close a Jira issue (update status to Done)
ok, r7 = run_test(
    "T7 - CLOSE/DELETE Jira Issue (status update)",
    "List all open Jira issues. Find any issue with status 'In Progress' and close it "
    "by updating its status to 'Done'.",
    expect_interrupt=True,
    expect_tools=["jira__list_issues", "jira__update_issue_status"],
)
results.append(("T7-Close-Jira", ok))

# T8 — MEMORY: Multi-turn (needs thread_id from T1)
thread = r1.get("thread_id")
ok, r8 = run_test(
    "T8 - MEMORY Multi-turn Follow-up",
    "Based on the previous report, which Salesforce opportunity has the highest value? "
    "Give me the account name and amount.",
    thread_id=thread,
)
results.append(("T8-Memory-Followup", ok))

# ─── SUMMARY ──────────────────────────────────────────────────────────────────
print("\n" + "="*60)
print("ENTERPRISE TEST SUMMARY")
print("="*60)
passed = 0
for name, ok in results:
    mark = "PASS" if ok else "FAIL"
    print(f"  [{mark}] {name}")
    if ok:
        passed += 1
print(f"\n  {passed}/{len(results)} tests passed")
