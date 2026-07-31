"""LangGraph StateGraph builder — HUB_MODE-aware.

HUB_MODE dispatch:
  legacy        → feature 004 tri-agent pipeline (unchanged)
  v6_memory+    → same pipeline but compiled with AsyncPostgresSaver
  v6_hitl+      → adds write_approval_gate inside data_gathering tool loop  [Wave 2]
  v6_planexec+  → replaces data_gathering with plan-execute subgraph        [Wave 3]
  v6_synthesis+ → adds synthesis_node between plan-execute and report_compiler [Wave 4]
  v6            → full supervisor + workers topology                         [Wave 5]
"""

import functools
import logging
from typing import Any, Optional

from langgraph.graph import StateGraph, END
from langchain_core.language_models import BaseChatModel

from graph.state import GraphState
from graph.router import route_after_ingest, route_after_analysis
from graph.clarification import ask_for_clarification
from graph.error_handler import generate_partial_result
from agents.data_gathering import data_gathering_agent
from agents.analysis import analysis_agent
from agents.report_compiler import report_compiler_agent
from mcp_clients.pool import MCPClientPool
from settings import settings

logger = logging.getLogger(__name__)


def _make_ingest_node(llm: BaseChatModel) -> Any:
    """Create the ingest node that classifies intent.

    Uses the mini LLM (if provided) since classification is a short, low-complexity
    task that does not require frontier model intelligence.
    """
    async def ingest_and_classify(state: GraphState) -> dict[str, Any]:
        from graph.classifier import classify_intent
        last_message = state["messages"][-1].content if state["messages"] else ""
        intent = await classify_intent(last_message, llm)
        return {"intent": intent, "active_agent": "ingest"}

    return ingest_and_classify


def _build_legacy_graph(
    pool: MCPClientPool,
    llm: BaseChatModel,
    pdf_generator: Any,
    checkpointer: Optional[Any] = None,
    llm_mini: Optional[BaseChatModel] = None,
) -> Any:
    """Feature 004 tri-agent graph — optionally compiled with a checkpointer.

    Also used for v6_memory and v6_hitl modes; the HITL gate is wired inside
    data_gathering_agent itself (not as a separate graph node).
    """
    tools = pool.get_tools()
    tool_map = pool.get_tool_map()
    _mini = llm_mini or llm   # fall back to full LLM if mini not provided

    graph = StateGraph(GraphState)

    ingest_node    = _make_ingest_node(_mini)
    data_node      = functools.partial(data_gathering_agent, tools=tools, llm=llm)
    analysis_node  = functools.partial(analysis_agent, tool_map=tool_map, llm=_mini)
    report_node    = functools.partial(report_compiler_agent, llm=llm, pdf_generator=pdf_generator)

    graph.add_node("ingest",          ingest_node)
    graph.add_node("data_gathering",  data_node)
    graph.add_node("analysis",        analysis_node)
    graph.add_node("report_compiler", report_node)
    graph.add_node("clarification",   ask_for_clarification)
    graph.add_node("error_summary",   generate_partial_result)

    graph.set_entry_point("ingest")

    graph.add_conditional_edges(
        "ingest",
        route_after_ingest,
        {"data_gathering": "data_gathering", "clarification": "clarification"},
    )
    graph.add_edge("data_gathering", "analysis")
    graph.add_conditional_edges(
        "analysis",
        route_after_analysis,
        {"data_gathering": "data_gathering", "report_compiler": "report_compiler", "error_summary": "error_summary"},
    )
    graph.add_edge("report_compiler", END)
    graph.add_edge("clarification",   END)
    graph.add_edge("error_summary",   END)

    compile_kwargs: dict[str, Any] = {}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    compiled = graph.compile(**compile_kwargs)
    logger.info("Graph compiled: legacy pipeline (checkpointer=%s)", checkpointer is not None)
    return compiled


def _build_planexec_graph(
    pool: MCPClientPool,
    llm: BaseChatModel,
    pdf_generator: Any,
    checkpointer: Optional[Any] = None,
    with_synthesis: bool = False,
    llm_mini: Optional[BaseChatModel] = None,
) -> Any:
    """Plan-and-execute graph for v6_planexec+ modes.

    When `with_synthesis=True` (v6_synthesis+), a synthesis_node is wired
    between analysis and report_compiler to produce cross-system insights.
    """
    from agents.plan_execute import build_planexec_subgraph

    tools = pool.get_tools()
    tool_map = pool.get_tool_map()
    _mini = llm_mini or llm

    planexec_sg    = build_planexec_subgraph(llm=llm, tools=tools)
    analysis_node  = functools.partial(analysis_agent, tool_map=tool_map, llm=_mini)
    report_node    = functools.partial(report_compiler_agent, llm=llm, pdf_generator=pdf_generator)

    graph = StateGraph(GraphState)
    graph.add_node("ingest",          _make_ingest_node(_mini))
    graph.add_node("data_gathering",  planexec_sg)
    graph.add_node("analysis",        analysis_node)
    graph.add_node("report_compiler", report_node)
    graph.add_node("clarification",   ask_for_clarification)
    graph.add_node("error_summary",   generate_partial_result)

    graph.set_entry_point("ingest")
    graph.add_conditional_edges(
        "ingest",
        route_after_ingest,
        {"data_gathering": "data_gathering", "clarification": "clarification"},
    )
    graph.add_edge("data_gathering", "analysis")

    if with_synthesis:
        from agents.synthesis import make_synthesis_node
        graph.add_node("synthesis", make_synthesis_node(llm))
        # Redirect analysis's 'report_compiler' route through synthesis first
        graph.add_conditional_edges(
            "analysis",
            route_after_analysis,
            {
                "data_gathering": "data_gathering",
                "report_compiler": "synthesis",   # intercept
                "error_summary": "error_summary",
            },
        )
        graph.add_edge("synthesis", "report_compiler")
    else:
        graph.add_conditional_edges(
            "analysis",
            route_after_analysis,
            {"data_gathering": "data_gathering", "report_compiler": "report_compiler", "error_summary": "error_summary"},
        )

    graph.add_edge("report_compiler", END)
    graph.add_edge("clarification",   END)
    graph.add_edge("error_summary",   END)

    compile_kwargs: dict[str, Any] = {}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    mode_label = "plan-execute+synthesis" if with_synthesis else "plan-execute"
    compiled = graph.compile(**compile_kwargs)
    logger.info("Graph compiled: %s (checkpointer=%s)", mode_label, checkpointer is not None)
    return compiled


def _build_v6_supervisor_graph(
    pool: MCPClientPool,
    llm: BaseChatModel,
    pdf_generator: Any,
    checkpointer: Optional[Any] = None,
    llm_mini: Optional[BaseChatModel] = None,
) -> Any:
    """Full v6 multi-agent graph: supervisor + 5 workers + synthesis + report_compiler.

    Architecture:
      ingest
        → data_gathering  (supervisor+workers topology as compiled subgraph)
        → tool_extractor  (converts ToolMessages to tool_outputs for canonical path)
        → analysis
        → synthesis        (cross-system insights)
        → report_compiler
    """
    from agents.workers.worker_builders import build_all_workers
    from agents.synthesis import make_synthesis_node
    from graph.supervisor import build_supervisor_graph, make_tool_output_extractor_node

    tools = pool.get_tools()
    tool_map = pool.get_tool_map()
    _mini = llm_mini or llm

    # Build 5 domain workers
    workers = build_all_workers(llm=llm, tools=tools)

    # Build supervisor topology (canonical or fallback based on HUB_SUPERVISOR env)
    # The supervisor subgraph is wired as the 'data_gathering' node
    supervisor_graph = build_supervisor_graph(
        llm=llm,
        workers=workers,
        checkpointer=checkpointer,
    )

    analysis_node = functools.partial(analysis_agent, tool_map=tool_map, llm=_mini)
    report_node   = functools.partial(report_compiler_agent, llm=llm, pdf_generator=pdf_generator)
    synthesis_fn  = make_synthesis_node(llm)
    extractor_fn  = make_tool_output_extractor_node()

    graph = StateGraph(GraphState)
    graph.add_node("ingest",          _make_ingest_node(_mini))
    graph.add_node("data_gathering",  supervisor_graph)      # supervisor topology
    graph.add_node("tool_extractor",  extractor_fn)           # converts msgs to tool_outputs
    graph.add_node("analysis",        analysis_node)
    graph.add_node("synthesis",       synthesis_fn)
    graph.add_node("report_compiler", report_node)
    graph.add_node("clarification",   ask_for_clarification)
    graph.add_node("error_summary",   generate_partial_result)

    graph.set_entry_point("ingest")
    graph.add_conditional_edges(
        "ingest",
        route_after_ingest,
        {"data_gathering": "data_gathering", "clarification": "clarification"},
    )
    graph.add_edge("data_gathering", "tool_extractor")  # extract before analysis
    graph.add_edge("tool_extractor", "analysis")
    graph.add_conditional_edges(
        "analysis",
        route_after_analysis,
        {
            "data_gathering": "data_gathering",
            "report_compiler": "synthesis",   # always route through synthesis in v6
            "error_summary": "error_summary",
        },
    )
    graph.add_edge("synthesis",       "report_compiler")
    graph.add_edge("report_compiler", END)
    graph.add_edge("clarification",   END)
    graph.add_edge("error_summary",   END)

    compile_kwargs: dict[str, Any] = {}
    if checkpointer is not None:
        compile_kwargs["checkpointer"] = checkpointer

    compiled = graph.compile(**compile_kwargs)
    logger.info("Graph compiled: v6 supervisor+workers (checkpointer=%s)", checkpointer is not None)
    return compiled


def build_graph(
    pool: MCPClientPool,
    llm: BaseChatModel,
    pdf_generator: Any,
    checkpointer: Optional[Any] = None,
    llm_mini: Optional[BaseChatModel] = None,
) -> Any:
    """Build and compile the LangGraph workflow according to HUB_MODE."""
    mode = settings.hub_mode

    if settings.hub_mode == "legacy":
        return _build_legacy_graph(pool, llm, pdf_generator, checkpointer=None, llm_mini=llm_mini)

    if settings.hub_mode == "v6":
        return _build_v6_supervisor_graph(pool, llm, pdf_generator, checkpointer=checkpointer, llm_mini=llm_mini)

    if settings.hub_mode_at_least("v6_planexec"):
        with_synthesis = settings.hub_mode_at_least("v6_synthesis")
        return _build_planexec_graph(
            pool, llm, pdf_generator,
            checkpointer=checkpointer,
            with_synthesis=with_synthesis,
            llm_mini=llm_mini,
        )

    if settings.hub_mode_at_least("v6_memory"):
        return _build_legacy_graph(pool, llm, pdf_generator, checkpointer=checkpointer, llm_mini=llm_mini)

    logger.warning("Unknown HUB_MODE '%s', falling back to legacy", mode)
    return _build_legacy_graph(pool, llm, pdf_generator, checkpointer=None, llm_mini=llm_mini)
