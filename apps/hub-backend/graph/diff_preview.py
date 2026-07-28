"""Diff preview builder for the HITL approval card.

For Wave 2 (v6_hitl), produces a simple structural diff from the proposed
tool args without a live read-back MCP call.  This is sufficient to show
the user WHAT will change and with WHAT values.

Wave 3 (v6_planexec) can extend this with a paired read tool call to show
the actual current state of the entity being updated.

Spec ref: data-model.md §2.2 (diff_preview field)
Task: T205 (Wave 2 — HITL)
"""

from typing import Any, Optional

# Maps write tool → paired read tool for future live read-back (Wave 3).
# Currently unused in Wave 2 but kept here as the canonical source of truth.
_READBACK_MAP: dict[str, str] = {
    "salesforce__create_account":    "salesforce__list_accounts",
    "salesforce__update_opportunity": "salesforce__list_opportunities",
    "salesforce__log_activity":       "salesforce__list_accounts",
    "sap__create_purchase_order":     "sap__list_vendors",
    "sap__update_inventory":          "sap__list_materials",
    "workday__create_leave_request":  "workday__list_employees",
    "workday__update_employee":       "workday__list_employees",
    "jira__create_issue":             "jira__list_issues",
    "jira__update_issue_status":      "jira__get_issue",
    "jira__add_comment":              "jira__get_issue",
}


def build_diff_preview(
    operation: str,
    tool_args: dict[str, Any],
    current_entity: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Build a {before, after} diff dict for the ApprovalCard UI.

    Args:
        operation:      "create" | "update" | "delete"
        tool_args:      proposed arguments for the write tool
        current_entity: optional current state fetched from the system
                        (used for update/delete; None for create)

    Returns:
        dict with keys:
          before: current entity state (None for creates)
          after:  proposed new state (None for deletes after this point)
    """
    if operation == "create":
        return {"before": None, "after": tool_args}

    if operation == "delete":
        return {"before": current_entity or tool_args, "after": None}

    # update: show what we know changed
    if current_entity:
        # Merge: show current state with proposed changes highlighted
        merged_after = {**current_entity, **tool_args}
        return {"before": current_entity, "after": merged_after}

    # No current entity available — show args as both before (unknown) and after
    return {"before": None, "after": tool_args}


def format_human_summary(
    tool_name: str,
    operation: str,
    tool_args: dict[str, Any],
) -> str:
    """Generate a concise human-readable description of the proposed write operation.

    Avoids LLM calls — built deterministically from tool name and args.
    """
    system, action = (tool_name.split("__", 1) + [""])[:2]
    system_label = system.capitalize()

    # Extract the most informative identifier from args
    id_fields = ("name", "title", "subject", "id", "issue_key", "employee_id", "account_id")
    entity_label = ""
    for field in id_fields:
        val = tool_args.get(field)
        if val:
            entity_label = f" ‘{val}’"
            break

    if operation == "create":
        return f"Create {system_label} {action.replace('create_', '').replace('_', ' ')}{entity_label}"
    if operation == "update":
        changed = ", ".join(f"{k}={v}" for k, v in list(tool_args.items())[:3])
        return f"Update {system_label} {action.replace('update_', '').replace('_', ' ')}{entity_label}: {changed}"
    if operation == "delete":
        return f"Delete {system_label} {action.replace('delete_', '').replace('_', ' ')}{entity_label}"
    return f"{system_label}: {action.replace('_', ' ')}{entity_label}"
