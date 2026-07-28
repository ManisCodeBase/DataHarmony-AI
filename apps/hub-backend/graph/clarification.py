"""Clarification node — asks user for clarification on ambiguous intent."""

from typing import Any
from langchain_core.messages import AIMessage
from graph.state import GraphState, log_node_start, log_node_end

CLARIFICATION_QUESTION = (
    "I'm not sure what you'd like me to do. Could you please clarify? "
    "For example:\n"
    "- **Read data**: 'Show me the top 5 Salesforce accounts'\n"
    "- **Write data**: 'Create a new Jira ticket for the login bug'\n"
    "- **Mixed**: 'Update the SAP product price and show the inventory report'"
)


def ask_for_clarification(state: GraphState) -> dict[str, Any]:
    """Return a clarification request to the user."""
    log_entry = log_node_start(state, "clarification")
    node_log = list(state.get("node_execution_log", []))
    node_log.append(log_node_end(log_entry))

    return {
        "active_agent": "clarification",
        "messages": [AIMessage(content=CLARIFICATION_QUESTION)],
        "node_execution_log": node_log[-6:],
    }
