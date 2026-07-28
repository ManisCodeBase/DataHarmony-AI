"""Worker subgraph builders for Wave 5 supervisor/worker topology.

Each `build_*_worker(llm, tools)` factory:
  1. Filters the full tool list to only that system's tools
  2. Loads the domain-specific system prompt from agents/workers/*.md
  3. Creates a `create_react_agent` subgraph named for the system
  4. Returns the compiled subgraph ready for use by the supervisor

Workers use `create_react_agent` from `langgraph.prebuilt` — a simple
ReAct agent with tool-calling. The supervisor dispatches sub-questions to
each worker via handoff_tool primitives.

Spec ref: US-006-05, FR-501, FR-506
Task: T502 (Wave 5)
"""

import logging
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.prebuilt import create_react_agent

logger = logging.getLogger(__name__)

_WORKERS_DIR = Path(__file__).parent


def _load_prompt(filename: str) -> str:
    """Load a worker system prompt from agents/workers/<filename>."""
    path = _WORKERS_DIR / filename
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        logger.warning("Worker prompt file not found: %s — using empty prompt", path)
        return ""


def _scoped_tools(tools: list[BaseTool], prefix: str) -> list[BaseTool]:
    """Return only tools whose name starts with `prefix`."""
    scoped = [t for t in tools if t.name.startswith(f"{prefix}__")]
    if not scoped:
        logger.warning("No tools found with prefix '%s__' — worker will have no tools", prefix)
    return scoped


def build_salesforce_worker(llm: BaseChatModel, tools: list[BaseTool]) -> Any:
    """Salesforce CRM worker — 7 tools (list_accounts, get_account, create_account,
    list_opportunities, update_opportunity, log_activity, ping)."""
    return create_react_agent(
        model=llm,
        tools=_scoped_tools(tools, "salesforce"),
        prompt=_load_prompt("salesforce.md"),
        name="salesforce_agent",
    )


def build_sap_worker(llm: BaseChatModel, tools: list[BaseTool]) -> Any:
    """SAP ERP worker — 7 tools (list_materials, get_inventory, create_purchase_order,
    update_inventory, list_vendors, get_cost_center_spend, ping)."""
    return create_react_agent(
        model=llm,
        tools=_scoped_tools(tools, "sap"),
        prompt=_load_prompt("sap.md"),
        name="sap_agent",
    )


def build_workday_worker(llm: BaseChatModel, tools: list[BaseTool]) -> Any:
    """Workday HRM worker — 6 tools (list_employees, get_employee, create_leave_request,
    update_employee, get_payroll_summary, ping)."""
    return create_react_agent(
        model=llm,
        tools=_scoped_tools(tools, "workday"),
        prompt=_load_prompt("workday.md"),
        name="workday_agent",
    )


def build_jira_worker(llm: BaseChatModel, tools: list[BaseTool]) -> Any:
    """Jira PM worker — 7 tools (list_issues, get_issue, create_issue, update_issue_status,
    list_sprints, add_comment, ping)."""
    return create_react_agent(
        model=llm,
        tools=_scoped_tools(tools, "jira"),
        prompt=_load_prompt("jira.md"),
        name="jira_agent",
    )


def build_local_worker(llm: BaseChatModel, tools: list[BaseTool]) -> Any:
    """Local/internal data worker — 5 tools (get_employee, get_cost_center, get_org_chart,
    list_internal_projects, ping)."""
    return create_react_agent(
        model=llm,
        tools=_scoped_tools(tools, "local"),
        prompt=_load_prompt("local.md"),
        name="local_agent",
    )


def build_all_workers(
    llm: BaseChatModel,
    tools: list[BaseTool],
) -> dict[str, Any]:
    """Build all 5 domain workers and return them keyed by agent name."""
    workers = {
        "salesforce_agent": build_salesforce_worker(llm, tools),
        "sap_agent":        build_sap_worker(llm, tools),
        "workday_agent":    build_workday_worker(llm, tools),
        "jira_agent":       build_jira_worker(llm, tools),
        "local_agent":      build_local_worker(llm, tools),
    }
    logger.info(
        "Built %d workers: %s",
        len(workers),
        list(workers.keys()),
    )
    return workers
