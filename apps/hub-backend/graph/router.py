"""Conditional routing functions for the LangGraph workflow."""

from graph.state import GraphState, MAX_RETRY_COUNT


def route_after_ingest(state: GraphState) -> str:
    """Route after the ingest/classify node."""
    intent = state.get("intent", "unknown")
    if intent == "clarification_needed":
        return "clarification"
    return "data_gathering"


def route_after_analysis(state: GraphState) -> str:
    """Route after the analysis/validation node."""
    retry_count = state.get("retry_count", 0)
    validation = state.get("validation_results", {})
    operation_statuses = state.get("operation_statuses", [])

    # Short-circuit: if every tool call succeeded, compile the report immediately.
    # This prevents the LLM validator from fabricating retry needs on valid data.
    if operation_statuses and all(op["success"] for op in operation_statuses):
        return "report_compiler"

    if retry_count >= MAX_RETRY_COUNT:
        # Even at max retries, compile if we have any successful data rather than
        # returning an error with nothing useful for the user.
        if any(op["success"] for op in operation_statuses):
            return "report_compiler"
        return "error_summary"

    needs_retry = validation.get("needs_retry", False)
    all_valid = validation.get("all_valid", True)

    if needs_retry and not all_valid:
        return "data_gathering"

    return "report_compiler"
