"""Hand-rolled fallback supervisor for Wave 5 multi-agent topology.

Used when:
  - `langgraph-supervisor` is not installed
  - `HUB_SUPERVISOR=fallback` env var is set

This supervisor uses a standard LangGraph StateGraph with Command-based routing:
  supervisor_node → Command(goto="salesforce_agent") → worker → back to supervisor

Handoff cap (MAX_HANDOFFS_PER_TURN) is enforced deterministically by Python,
never by the LLM.

Workers are the plan-execute subgraphs from Wave 3 (build_planexec_subgraph),
which correctly populate tool_outputs / operation_statuses directly in
GraphState. No post-processing extractor is needed.

Spec ref: research.md §8
Task: T508 (Wave 5)
"""

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.types import Command
from pydantic import BaseModel, Field

from graph.constants import MAX_HANDOFFS_PER_TURN
from graph.handoff_models import HandoffRecord, check_handoff_cap
from graph.state import GraphState

logger = logging.getLogger(__name__)

_SUPERVISOR_PROMPT_PATH = Path(__file__).parent.parent / "agents" / "supervisor.md"


class SupervisorDecision(BaseModel):
    """Structured output from the supervisor LLM."""

    next_worker: Optional[str] = Field(
        default=None,
        description="Name of the next worker to dispatch to, or null if done."
        " Must be one of: salesforce_agent, sap_agent, workday_agent, jira_agent, local_agent.",
    )
    sub_question: Optional[str] = Field(
        default=None,
        description="Focused sub-question for the chosen worker (required when next_worker is set).",
    )
    done: bool = Field(
        default=False,
        description="Set True when all necessary data has been gathered.",
    )
    reasoning: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Why this worker was chosen or why we are done.",
    )


_VALID_WORKERS = frozenset({
    "salesforce_agent", "sap_agent", "workday_agent", "jira_agent", "local_agent"
})


def _load_supervisor_prompt() -> str:
    try:
        return _SUPERVISOR_PROMPT_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return "You are an enterprise AI supervisor. Dispatch sub-questions to specialized workers."


def make_fallback_supervisor_node(llm: BaseChatModel, valid_workers: frozenset[str]):
    """Returns a supervisor_node that decides which worker to call next."""
    structured = llm.with_structured_output(SupervisorDecision)
    base_prompt = _load_supervisor_prompt()
    system_prompt = (
        f"{base_prompt}\n\n"
        f"Available workers: {', '.join(sorted(valid_workers))}\n"
        f"Maximum dispatches: {MAX_HANDOFFS_PER_TURN}\n\n"
        "Respond with a SupervisorDecision JSON. Set done=true when all data is gathered."
    )

    async def supervisor_node(state: GraphState) -> Command:
        handoff_count = state.get("handoff_count", 0)
        ts = datetime.now(timezone.utc).isoformat()

        # Enforce handoff cap deterministically
        if not check_handoff_cap(handoff_count, MAX_HANDOFFS_PER_TURN):
            logger.info(
                "[supervisor] Handoff cap (%d) reached — forcing done",
                MAX_HANDOFFS_PER_TURN,
            )
            return Command(
                goto=END,
                update={"pending_sse_events": [{
                    "type": "handoff_end",
                    "from_agent": "supervisor",
                    "to_agent": "none",
                    "success": True,
                    "result_summary": f"Handoff cap ({MAX_HANDOFFS_PER_TURN}) reached",
                    "timestamp": ts,
                }]},
            )

        # Ask LLM what to do next
        try:
            decision: SupervisorDecision = await structured.ainvoke(
                [SystemMessage(content=system_prompt)] + list(state["messages"])
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("[supervisor] LLM failed (%s) — ending", exc)
            return Command(goto=END, update={"pending_sse_events": []})

        if decision.done or not decision.next_worker:
            logger.info("[supervisor] Decision: done")
            return Command(goto=END, update={"pending_sse_events": []})

        worker = decision.next_worker
        if worker not in valid_workers:
            logger.warning("[supervisor] Unknown worker '%s' — ending", worker)
            return Command(goto=END, update={"pending_sse_events": []})

        sub_question = decision.sub_question or state["messages"][-1].content
        logger.info("[supervisor] Dispatching to %s: %s", worker, sub_question[:80])

        record = HandoffRecord(
            from_agent="supervisor",
            to_agent=worker,
            sub_question=sub_question,
        )
        existing_history = list(state.get("handoff_history", []))

        return Command(
            goto=worker,
            update={
                "handoff_count":   handoff_count + 1,
                "handoff_history": existing_history + [record.model_dump()],
                "pending_sse_events": [{
                    "type":         "handoff_start",
                    "from_agent":   "supervisor",
                    "to_agent":     worker,
                    "sub_question": sub_question,
                    "timestamp":    ts,
                }],
            },
        )

    return supervisor_node


def build_fallback_supervisor(
    llm: BaseChatModel,
    workers: dict[str, Any],
    checkpointer: Optional[Any] = None,
) -> Any:
    """Build and compile the hand-rolled fallback supervisor graph.

    Graph structure:
      supervisor_node → [workers] → supervisor_node (loop until done)

    Workers update tool_outputs / operation_statuses directly (plan-execute loop).
    Supervisor uses Command(goto=...) for routing + cap enforcement.
    """
    valid_workers = frozenset(workers.keys())
    supervisor_fn = make_fallback_supervisor_node(llm, valid_workers)

    sg = StateGraph(GraphState)
    sg.add_node("supervisor", supervisor_fn)

    for worker_name, worker_graph in workers.items():
        sg.add_node(worker_name, worker_graph)
        # After each worker, return to supervisor
        sg.add_edge(worker_name, "supervisor")

    sg.set_entry_point("supervisor")
    # supervisor uses Command(goto=...) so no explicit conditional edges needed

    compile_kwargs: dict[str, Any] = {"name": "supervisor_fallback"}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    compiled = sg.compile(**compile_kwargs)
    logger.info(
        "Fallback supervisor compiled with %d workers: %s",
        len(workers),
        list(workers.keys()),
    )
    return compiled
