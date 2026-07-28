"""Authoritative read/write/ping classification for all 32 MCP tools.

This is the ground-truth registry used by write_approval_gate to verify
that every step operation is correctly classified — regardless of what the
LLM planner puts in PlanStep.operation. This prevents prompt-injection
or LLM hallucination from bypassing the HITL approval gate.

Source of truth: docs/ARCHITECTURE.md §3 (MCP Tool Registry).

Constitution principle: 'Write Tool Registry — the approval gate always
cross-checks against it, never trusts LLM-generated operation fields alone.'
"""

from typing import Literal

OperationKind = Literal["read", "write", "ping"]

# Maps tool_name → operation kind.
# Counts: 14 read, 13 write, 5 ping = 32 total.
TOOL_OPERATION_REGISTRY: dict[str, OperationKind] = {
    # ── Local MCP (5 tools) ─────────────────────────────────────────────────
    "local__get_employee":          "read",
    "local__get_cost_center":       "read",
    "local__get_org_chart":         "read",
    "local__list_internal_projects": "read",
    "local__ping":                  "ping",

    # ── Salesforce MCP (7 tools) ─────────────────────────────────────────────
    "salesforce__list_accounts":    "read",
    "salesforce__get_account":      "read",
    "salesforce__create_account":   "write",
    "salesforce__update_opportunity": "write",
    "salesforce__list_opportunities": "read",
    "salesforce__log_activity":     "write",
    "salesforce__ping":             "ping",

    # ── SAP MCP (7 tools) ────────────────────────────────────────────────────
    "sap__get_inventory":           "read",
    "sap__list_materials":          "read",
    "sap__create_purchase_order":   "write",
    "sap__update_inventory":        "write",
    "sap__list_vendors":            "read",
    "sap__get_cost_center_spend":   "read",
    "sap__ping":                    "ping",

    # ── Workday MCP (6 tools) ────────────────────────────────────────────────
    "workday__get_employee":        "read",
    "workday__list_employees":      "read",
    "workday__create_leave_request": "write",
    "workday__update_employee":     "write",
    "workday__get_payroll_summary": "read",
    "workday__ping":                "ping",

    # ── Jira MCP (7 tools) ───────────────────────────────────────────────────
    "jira__list_issues":            "read",
    "jira__get_issue":              "read",
    "jira__create_issue":           "write",
    "jira__update_issue_status":    "write",
    "jira__list_sprints":           "read",
    "jira__add_comment":            "write",
    "jira__ping":                   "ping",
}

# Derived sets for O(1) membership tests used by the approval gate.
WRITE_TOOLS: frozenset[str] = frozenset(
    name for name, kind in TOOL_OPERATION_REGISTRY.items() if kind == "write"
)
READ_TOOLS: frozenset[str] = frozenset(
    name for name, kind in TOOL_OPERATION_REGISTRY.items() if kind == "read"
)
PING_TOOLS: frozenset[str] = frozenset(
    name for name, kind in TOOL_OPERATION_REGISTRY.items() if kind == "ping"
)

assert len(TOOL_OPERATION_REGISTRY) == 32, (
    f"Registry must contain exactly 32 tools; found {len(TOOL_OPERATION_REGISTRY)}"
)
assert len(WRITE_TOOLS) == 10, f"Expected 10 write tools; found {len(WRITE_TOOLS)}"
assert len(READ_TOOLS) == 17, f"Expected 17 read tools; found {len(READ_TOOLS)}"
assert len(PING_TOOLS) == 5, f"Expected 5 ping tools; found {len(PING_TOOLS)}"


def get_operation(tool_name: str) -> OperationKind:
    """Return the canonical operation kind for a tool name.

    Raises ValueError for any unknown tool — ensures the registry is kept
    in sync with the MCP tool set.
    """
    try:
        return TOOL_OPERATION_REGISTRY[tool_name]
    except KeyError as exc:
        raise ValueError(
            f"Unknown tool '{tool_name}'. "
            "Update TOOL_OPERATION_REGISTRY in graph/tool_registry.py "
            "if a new MCP tool was added."
        ) from exc


def is_write_tool(tool_name: str) -> bool:
    """Return True if the tool mutates enterprise data (create/update/delete).

    This is the authoritative check used by write_approval_gate — do NOT
    use PlanStep.operation directly, as it comes from the LLM and may be
    misclassified.
    """
    return get_operation(tool_name) == "write"


# Maps each WRITE tool to its specific sub-operation type.
# Used by write_approval_gate to populate ApprovalRequest.operation
# which expects Literal["create","update","delete"] rather than "write".
WRITE_SUBOPERATION_MAP: dict[str, str] = {
    "salesforce__create_account":    "create",
    "salesforce__update_opportunity": "update",
    "salesforce__log_activity":       "create",
    "sap__create_purchase_order":     "create",
    "sap__update_inventory":          "update",
    "workday__create_leave_request":  "create",
    "workday__update_employee":       "update",
    "jira__create_issue":             "create",
    "jira__update_issue_status":      "update",
    "jira__add_comment":              "create",
}


def get_write_suboperation(tool_name: str) -> str:
    """Return the specific sub-operation kind ('create', 'update', or 'delete') for a write tool.

    Falls back to inferring from the tool name if not in the explicit map.
    Raises ValueError for non-write tools.
    """
    if get_operation(tool_name) != "write":
        raise ValueError(f"Tool '{tool_name}' is not a write tool")
    if tool_name in WRITE_SUBOPERATION_MAP:
        return WRITE_SUBOPERATION_MAP[tool_name]
    # Fallback inference from tool name suffix
    name = tool_name.lower()
    if any(k in name for k in ("create", "add", "log", "insert", "new", "post")):
        return "create"
    if any(k in name for k in ("update", "edit", "modify", "set", "patch")):
        return "update"
    if any(k in name for k in ("delete", "remove", "purge")):
        return "delete"
    return "create"  # safe default
