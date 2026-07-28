"""Plan-and-Execute loop nodes: planner, executor, observer.

Architecture:
  _build_planexec_subgraph() compiles a standalone LangGraph subgraph:

    planner → executor → observer → (executor | planner | END)

  The subgraph is wired into the main graph as the "data_gathering" node in
  HUB_MODE=v6_planexec+.  Its END maps back to the main graph's "analysis" node.

SSE events emitted via state["pending_sse_events"]:
  plan_created, plan_step_start, plan_step_end, plan_replanned, plan_complete

Spec ref: US-006-03
Tasks: T303 (planner), T304 (executor), T305 (observer), T307 (subgraph builder)
"""

import asyncio
import functools
import json
import logging
import time
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph, END
from langgraph.types import Command
from pydantic import BaseModel, Field

from agents.plan_models import Plan, PlanStep, PlanStepResult
from agents.template_resolver import resolve_args, TemplateResolutionError
from graph.approval_gate import gate_write_tool_call, apply_approval_decision
from graph.constants import (
    MAX_PLAN_STEPS,
    MAX_REPLANS_PER_TURN,
    MAX_RETRIES_PER_STEP,
)
from graph.state import GraphState, OperationStatus
from graph.tool_registry import get_operation, TOOL_OPERATION_REGISTRY
from settings import settings

logger = logging.getLogger(__name__)

_PLANNER_TIMEOUT_S = 30.0
_EXECUTOR_STEP_TIMEOUT_S = 60.0
_OBSERVER_TIMEOUT_S = 15.0


# ── ObserverDecision ──────────────────────────────────────────────────────────

class ObserverDecision(BaseModel):
    """Structured output from the observer LLM."""

    decision: Literal["next_step", "replan", "done"]
    replan_reason: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Required when decision=replan. Explain why the plan needs to change.",
    )
    skip_failed_step: bool = Field(
        default=False,
        description="Set True when step has reached max retries and should be skipped.",
    )


# ── Planner node (T303) ───────────────────────────────────────────────────────

def _build_planner_system_prompt() -> str:
    """Build the planner system prompt that includes the available tools."""
    tool_lines = "\n".join(
        f"  - {name} ({op})"
        for name, op in sorted(TOOL_OPERATION_REGISTRY.items())
    )
    with open(
        __import__("pathlib").Path(__file__).parent / "planner.md",
        encoding="utf-8",
    ) as f:
        base_prompt = f.read()
    return f"{base_prompt}\n\n## Available tools\n{tool_lines}"


def make_planner_node(llm: BaseChatModel):
    """Factory: returns a planner_node callable suitable for StateGraph.add_node."""
    _system_prompt = _build_planner_system_prompt()
    structured_llm = llm.with_structured_output(Plan, method="json_mode")

    async def planner_node(state: GraphState) -> dict[str, Any]:
        replan_count = state.get("replan_count", 0)
        logger.info("[planner] Starting (replan_count=%d)", replan_count)

        ts = datetime.now(timezone.utc).isoformat()
        try:
            plan: Plan = await asyncio.wait_for(
                structured_llm.ainvoke(
                    [SystemMessage(content=_system_prompt)] + list(state["messages"])
                ),
                timeout=_PLANNER_TIMEOUT_S,
            )
        except asyncio.TimeoutError:
            logger.error("[planner] Timed out after %ds", _PLANNER_TIMEOUT_S)
            # Return a minimal single-step error plan so the executor/observer can handle gracefully
            return {
                "plan": None,
                "current_step_index": 0,
                "plan_step_results": [],
                "pending_sse_events": [{
                    "type": "error",
                    "message": "Planner timed out. No plan produced.",
                    "timestamp": ts,
                }],
            }
        except Exception as exc:  # noqa: BLE001
            logger.exception("[planner] LLM call failed: %s", exc)
            return {
                "plan": None,
                "current_step_index": 0,
                "plan_step_results": [],
                "pending_sse_events": [{
                    "type": "error",
                    "message": f"Planner error: {exc}",
                    "timestamp": ts,
                }],
            }

        plan_dict = plan.model_dump()
        logger.info("[planner] Created plan with %d steps: %s", len(plan.steps), plan.goal)

        return {
            "plan": plan_dict,
            "current_step_index": 0,
            "plan_step_results": [],
            "pending_sse_events": [{
                "type": "plan_created",
                "goal": plan.goal,
                "steps": [
                    {
                        "index": s.index,
                        "tool_name": s.tool_name,
                        "system": s.system,
                        "operation": s.operation,
                        "reasoning": s.reasoning,
                    }
                    for s in plan.steps
                ],
                "timestamp": ts,
            }],
        }

    return planner_node


# ── Executor node (T304) ──────────────────────────────────────────────────────

def make_executor_node(tool_map: dict[str, BaseTool]):
    """Factory: returns an executor_node callable."""

    async def executor_node(state: GraphState) -> dict[str, Any]:  # noqa: PLR0912
        plan_dict = state.get("plan")
        if plan_dict is None:
            # Planner failed to produce a plan
            return {"pending_sse_events": [{"type": "plan_complete",
                                             "total_steps": 0,
                                             "successful_steps": 0,
                                             "timestamp": datetime.now(timezone.utc).isoformat()}]}
        plan = Plan.model_validate(plan_dict)
        step_idx = state.get("current_step_index", 0)

        if step_idx >= len(plan.steps):
            # All steps done
            return {"pending_sse_events": []}

        step = plan.step_at(step_idx)
        ts_start = datetime.now(timezone.utc)

        # Emit step_start event
        step_results_so_far = state.get("plan_step_results", [])
        sse_events: list[dict[str, Any]] = []

        # Resolve template args
        try:
            resolved = resolve_args(step.args_template, step_results_so_far)
        except TemplateResolutionError as exc:
            logger.warning("[executor] Template resolution failed for step %d: %s", step_idx, exc)
            result = PlanStepResult(
                step_index=step_idx,
                tool_name=step.tool_name,
                resolved_args=step.args_template,
                success=False,
                error_message=f"Template resolution failed: {exc}",
            )
            return _executor_return(state, result, sse_events)

        sse_events.append({
            "type": "plan_step_start",
            "step_index": step_idx,
            "tool_name": step.tool_name,
            "resolved_args": resolved,
            "timestamp": ts_start.isoformat(),
        })

        # HITL approval gate for write tools
        if settings.hub_mode_at_least("v6_hitl"):
            try:
                op_kind = get_operation(step.tool_name)
            except ValueError:
                op_kind = "read"
            if op_kind == "write":
                decision = gate_write_tool_call(
                    step.tool_name, resolved, thread_id=state.get("thread_id")
                )
                should_exec, resolved = apply_approval_decision(decision, resolved)
                if not should_exec:
                    result = PlanStepResult(
                        step_index=step_idx,
                        tool_name=step.tool_name,
                        resolved_args=resolved,
                        success=False,
                        error_message=f"Write rejected: {decision.get('reason', 'rejected')}",
                    )
                    return _executor_return(state, result, sse_events)

        # Execute the tool
        tool = tool_map.get(step.tool_name)
        if tool is None:
            result = PlanStepResult(
                step_index=step_idx,
                tool_name=step.tool_name,
                resolved_args=resolved,
                success=False,
                error_message=f"Tool '{step.tool_name}' not found in pool",
            )
            return _executor_return(state, result, sse_events)

        start_ts = time.time()
        try:
            raw = await asyncio.wait_for(
                tool.ainvoke(resolved),
                timeout=_EXECUTOR_STEP_TIMEOUT_S,
            )
            duration_ms = round((time.time() - start_ts) * 1000, 2)

            # Unwrap MCP content-block format if present
            parsed = _unwrap_mcp_result(raw)

            result = PlanStepResult(
                step_index=step_idx,
                tool_name=step.tool_name,
                resolved_args=resolved,
                success=True,
                result=parsed,
                duration_ms=duration_ms,
                started_at=ts_start.isoformat(),
                ended_at=datetime.now(timezone.utc).isoformat(),
            )
        except asyncio.TimeoutError:
            result = PlanStepResult(
                step_index=step_idx,
                tool_name=step.tool_name,
                resolved_args=resolved,
                success=False,
                error_message=f"Tool timed out after {_EXECUTOR_STEP_TIMEOUT_S}s",
            )
        except Exception as exc:  # noqa: BLE001
            result = PlanStepResult(
                step_index=step_idx,
                tool_name=step.tool_name,
                resolved_args=resolved,
                success=False,
                error_message=str(exc),
            )

        return _executor_return(state, result, sse_events)

    return executor_node


def _unwrap_mcp_result(raw: Any) -> dict[str, Any]:
    """Unwrap MCP content-block format [{"type":"text","text":"...json..."}] if present."""
    if isinstance(raw, list) and raw and isinstance(raw[0], dict) and "type" in raw[0]:
        try:
            text = raw[0].get("text", "")
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
            return {"items": parsed} if isinstance(parsed, list) else {"value": parsed}
        except (json.JSONDecodeError, IndexError):
            pass
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, list):
        return {"items": raw}
    return {"value": raw}


def _executor_return(
    state: GraphState,
    result: PlanStepResult,
    sse_events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build the state update returned by executor_node."""
    system = result.tool_name.split("__")[0] if "__" in result.tool_name else "unknown"

    sse_events.append({
        "type": "plan_step_end",
        "step_index": result.step_index,
        "tool_name": result.tool_name,
        "success": result.success,
        "result_preview": str(result.result)[:200] if result.result else None,
        "error_message": result.error_message,
        "duration_ms": result.duration_ms,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    # Accumulate tool_outputs + operation_statuses for analysis compat
    existing_outputs = list(state.get("tool_outputs", []))
    existing_statuses = list(state.get("operation_statuses", []))
    existing_results = list(state.get("plan_step_results", []))

    if result.success and result.result:
        existing_outputs.append({
            "tool": result.tool_name,
            "system": system,
            "args": result.resolved_args,
            "result": result.result,
            "success": True,
            "duration_ms": result.duration_ms,
        })
    existing_statuses.append(OperationStatus(
        system=system,
        tool_name=result.tool_name,
        operation=result.tool_name.split("__")[1].split("_")[0] if "__" in result.tool_name else "unknown",
        success=result.success,
        error_message=result.error_message,
    ))
    existing_results.append(result.model_dump())

    return {
        "plan_step_results": existing_results,
        "tool_outputs": existing_outputs,
        "operation_statuses": existing_statuses,
        "pending_sse_events": sse_events,
    }


# ── Observer node (T305) ──────────────────────────────────────────────────────

def make_observer_node(llm: BaseChatModel):
    """Factory: returns an observer_node callable."""
    structured_llm = llm.with_structured_output(ObserverDecision)

    try:
        with open(
            __import__("pathlib").Path(__file__).parent / "observer.md",
            encoding="utf-8",
        ) as f:
            _system_prompt = f.read()
    except FileNotFoundError:
        _system_prompt = "You are an observer evaluating plan execution progress."

    async def observer_node(state: GraphState) -> Command:
        plan_dict = state.get("plan")
        step_results = state.get("plan_step_results", [])
        step_idx = state.get("current_step_index", 0)
        replan_count = state.get("replan_count", 0)
        ts = datetime.now(timezone.utc).isoformat()

        # If planner produced no plan, exit
        if plan_dict is None:
            return Command(
                goto=END,
                update={"pending_sse_events": [{
                    "type": "plan_complete",
                    "total_steps": 0,
                    "successful_steps": 0,
                    "timestamp": ts,
                }]},
            )

        plan = Plan.model_validate(plan_dict)
        last_result = step_results[-1] if step_results else None

        # Build observer context
        context_lines = [
            f"Goal: {plan.goal}",
            f"Total steps: {len(plan.steps)}",
            f"Current step index: {step_idx}",
            f"Replan count: {replan_count}/{MAX_REPLANS_PER_TURN}",
        ]
        if last_result:
            context_lines.append(
                f"Last step result: success={last_result.get('success')}, "
                f"error={last_result.get('error_message')}"
            )

        # Determine if last step failed and handle retry/skip logic
        if last_result and not last_result.get("success"):
            retry_count = last_result.get("retry_count", 0)
            if retry_count < MAX_RETRIES_PER_STEP:
                # Retry the current step (increment retry count in place)
                updated_results = list(step_results)
                updated_results[-1] = {**last_result, "retry_count": retry_count + 1}
                return Command(
                    goto="executor",
                    update={
                        "plan_step_results": updated_results,
                        "pending_sse_events": [],
                    },
                )

        # All retries exhausted for this step OR step succeeded — ask observer LLM
        try:
            decision: ObserverDecision = await asyncio.wait_for(
                structured_llm.ainvoke(
                    [SystemMessage(content=_system_prompt + "\n\n" + "\n".join(context_lines))]
                    + list(state["messages"])
                ),
                timeout=_OBSERVER_TIMEOUT_S,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("[observer] LLM call failed (%s), defaulting to next_step", exc)
            decision = ObserverDecision(decision="next_step")

        next_idx = step_idx + 1
        total_steps = len(plan.steps)
        successful = sum(1 for r in step_results if r.get("success"))

        if decision.decision == "replan" and replan_count < MAX_REPLANS_PER_TURN:
            logger.info("[observer] Replanning: %s", decision.replan_reason)
            return Command(
                goto="planner",
                update={
                    "replan_count": replan_count + 1,
                    "current_step_index": 0,
                    "plan_step_results": [],
                    "pending_sse_events": [{
                        "type": "plan_replanned",
                        "reason": decision.replan_reason or "Observer requested replan",
                        "old_step_count": total_steps,
                        "new_step_count": total_steps,  # actual count updated after replan
                        "timestamp": ts,
                    }],
                },
            )

        if decision.decision == "next_step" and next_idx < total_steps:
            return Command(
                goto="executor",
                update={
                    "current_step_index": next_idx,
                    "pending_sse_events": [],
                },
            )

        # done (or next_step but we've finished all steps, or replan cap hit)
        logger.info(
            "[observer] Plan complete: %d/%d steps succeeded", successful, total_steps
        )
        return Command(
            goto=END,
            update={
                "pending_sse_events": [{
                    "type": "plan_complete",
                    "total_steps": total_steps,
                    "successful_steps": successful,
                    "timestamp": ts,
                }],
            },
        )

    return observer_node


# ── Subgraph builder (T307) ───────────────────────────────────────────────────

def build_planexec_subgraph(
    llm: BaseChatModel,
    tools: list[BaseTool],
) -> Any:
    """Build and compile the plan-execute subgraph.

    Returns a compiled subgraph that can be used as a drop-in replacement for
    the data_gathering node in the main graph.

    Entry: planner_node  (LLM produces a Plan)
    Loop:  executor → observer → executor|planner|END
    Exit:  END → main graph continues to analysis node
    """
    tool_map = {t.name: t for t in tools}

    sg = StateGraph(GraphState)
    sg.add_node("planner",  make_planner_node(llm))
    sg.add_node("executor", make_executor_node(tool_map))
    sg.add_node("observer", make_observer_node(llm))

    sg.set_entry_point("planner")
    sg.add_edge("planner", "executor")
    sg.add_edge("executor", "observer")
    # observer uses Command(goto=...) so no explicit conditional edges needed

    return sg.compile()
