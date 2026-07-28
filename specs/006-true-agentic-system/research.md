# True Agentic System - Research

**Feature ID:** 006-true-agentic-system
**Spec Reference:** [spec.md](./spec.md)
**Plan Reference:** [plan.md](./plan.md)
**Created:** 2026-07-12

This document records the 2026 LangGraph ecosystem investigation that informed the technical choices in [plan.md](./plan.md). Each decision is grounded in an official package or documented pattern.

---

## 1. 2026 LangGraph Ecosystem Snapshot

| Package | Version Range Chosen | Role |
|---------|---------------------|------|
| `langgraph` | `>= 0.6, < 0.7` | Core graph runtime — `StateGraph`, `interrupt`, `Command`, `Send`, `deferred` nodes, node caching |
| `langgraph-checkpoint-postgres` | `>= 2.0, < 3` | `AsyncPostgresSaver` — durable state |
| `langgraph-supervisor` | `>= 0.1, < 0.2` | Canonical supervisor + worker construction |
| `langgraph.prebuilt` | shipped with `langgraph 0.6` | `create_react_agent`, `ToolNode` — worker building blocks |
| `langchain-openai` | `>= 0.3` | Azure OpenAI GPT-4o binding + `.with_structured_output()` |
| `langchain-mcp-adapters` | `>= 0.2` | MCP tool ↔ LangChain tool bridging (unchanged) |
| `langgraph-cli` | `>= 0.2` (dev only) | Local graph inspection + LangGraph Studio |
| `langsmith` | `>= 0.2` (optional) | Managed tracing when `LANGCHAIN_TRACING_V2=true` |

**Not chosen — with rationale:**

- `langgraph-swarm` — peer-to-peer handoff pattern. Better for equal-tier agents debating; our system is naturally **hierarchical** (one supervisor coordinates domain experts). Documented as fallback in section 8 below.
- `crewai`, `autogen` — outside LangGraph ecosystem, would abandon existing investments.
- `MemorySaver`, `SqliteSaver` — non-durable / single-user; do not meet NFR-103.
- `RedisSaver` — requires new infrastructure component; PostgreSQL already present.

---

## 2. Persistence: `AsyncPostgresSaver`

### Why this over alternatives
- Native LangGraph 0.6 integration; no adapter layer.
- Uses `asyncpg` — same driver already in the project.
- Idempotent `setup()` creates all tables — no separate migration tool needed for the checkpoint layer.
- Supports the full `Command(resume=...)` interrupt lifecycle.

### Wiring pattern (canonical 2026)

```python
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncConnectionPool(
        conninfo=settings.postgres_url,   # postgresql://.../mcp_demo
        max_size=20,
        kwargs={"autocommit": True, "row_factory": dict_row},
    ) as pool:
        checkpointer = AsyncPostgresSaver(pool)
        await checkpointer.setup()          # idempotent
        app.state.checkpointer = checkpointer
        yield
```

### Invocation contract
Every `graph.ainvoke(...)` and `graph.astream(...)` MUST pass `RunnableConfig` with `configurable={"thread_id": <uuid>}`. Without it, the checkpointer raises `ValueError`.

```python
config = {"configurable": {"thread_id": thread_id}}
async for event in graph.astream(inputs, config=config, stream_mode="values"):
    ...
```

---

## 3. Human-in-the-Loop: `interrupt()` + `Command(resume=...)`

### Why this over "state flag" hacks
- The 2026 canonical LangGraph HITL pattern.
- Interrupt state is **automatically persisted** to the checkpointer — survives backend restarts.
- Resume payload flows back into the interrupted node as the return value of `interrupt(...)`.
- Zero custom queue infrastructure.

### Pattern

```python
from langgraph.types import interrupt, Command

# INSIDE a node:
decision = interrupt({
    "type": "approval_required",
    "tool_name": step.tool_name,
    "tool_args": resolved_args,
    "human_summary": one_liner,
})
# Execution pauses here. When the caller invokes:
#   graph.ainvoke(Command(resume={"decision":"approve"}), config)
# the interrupt(...) call returns that dict.
if decision["decision"] == "approve":
    result = await tool.ainvoke(resolved_args)
elif decision["decision"] == "modify":
    result = await tool.ainvoke(decision["args"])
else:
    return {"operation_statuses": [...rejected record...]}
```

### Timeout implementation
LangGraph itself does not auto-timeout an `interrupt()`. We implement it via a **background cleanup task** in `hub-backend/routers/cleanup_router.py`:

```python
async def sweep_stale_approvals():
    stale = await checkpointer.list(filter={"pending_approval__expires_at__lt": now()})
    for cp in stale:
        await graph.ainvoke(
            Command(resume={"decision": "timeout"}),
            {"configurable": {"thread_id": cp.thread_id, "checkpoint_id": cp.id}},
        )
```
Runs every 60s.

---

## 4. Supervisor Pattern: `langgraph-supervisor`

### Why `create_supervisor` over hand-rolled router
- **Official 2026 API** — `pip install langgraph-supervisor`.
- Emits handoff tool calls as first-class events — visible in LangSmith and OTel with no extra work.
- Automatic message aggregation between workers.
- Supports both compiled subgraphs and `create_react_agent` results as workers.

### Pattern

```python
from langgraph_supervisor import create_supervisor
from langgraph.prebuilt import create_react_agent

workers = {
    "salesforce_agent": build_salesforce_worker(llm, sf_tools),
    "sap_agent":        build_sap_worker(llm, sap_tools),
    "workday_agent":    build_workday_worker(llm, wd_tools),
    "jira_agent":       build_jira_worker(llm, jira_tools),
    "local_agent":      build_local_worker(llm, local_tools),
}

supervisor_graph = create_supervisor(
    agents=list(workers.values()),
    model=llm,
    prompt=SUPERVISOR_PROMPT,          # in agents/supervisor.md
    output_mode="last_message",
    add_handoff_back_messages=True,
).compile(checkpointer=checkpointer, name="supervisor")
```

### Deterministic handoff cap
`langgraph-supervisor` does not natively cap handoffs. We enforce `MAX_HANDOFFS_PER_TURN = 8` in a **pre-handoff hook**:

```python
def handoff_cap_hook(state):
    if state["handoff_count"] >= MAX_HANDOFFS_PER_TURN:
        return Command(goto="synthesis_node")   # force early synthesis
```

---

## 5. Plan-and-Execute Pattern

### Why our custom subgraph over `plan-and-execute` from `langchain-experimental`
- `langchain-experimental` is unmaintained and does not integrate cleanly with LangGraph 0.6 checkpointing.
- Our version is tightly coupled to Pydantic-validated `Plan` — needed for determinism.
- Small enough (~250 LoC) to own outright.

### Reference architecture
1. **`planner_node`** — `llm.with_structured_output(Plan)`. Rejected plans → replan (max 2×).
2. **Template resolver** — pure Python; substitutes `{{$stepN.field.path[0].id}}` using dot/bracket accessors.
3. **`executor_node`** — one step per tick, wrapped in `asyncio.wait_for(60s)`.
4. **`observer_node`** — `llm.with_structured_output(ObserverDecision)` — chooses `next_step | replan | done`.

### Why structured output (`.with_structured_output()`) everywhere
- Deterministic parsing (Pydantic).
- Reject-and-retry on validation failure is a Python `except`, not an LLM instruction.
- Aligns with constitution's "no magic numbers / free-form JSON" principle.

---

## 6. Cross-System Synthesis Design

### Deterministic input grouping
Before invoking synthesis LLM, we group `tool_outputs` by `system` **in Python**:

```python
def _group_outputs_by_system(outputs: list[dict]) -> dict[str, list]:
    grouped: dict[str, list] = {}
    for out in outputs:
        grouped.setdefault(out["system"], []).append(out["result"])
    return grouped
```

If only one system is present, synthesis is skipped **by code**, never by LLM decision.

### Structured output enforces schema
`SynthesisFindings` is a strict Pydantic model. Empty findings are the natural default — no "did the LLM produce output?" ambiguity.

### Timeout & fallback
`asyncio.wait_for(structured.ainvoke(...), timeout=30)` — on timeout, node returns empty findings and emits a `warning` observability event. Graph does not fail.

---

## 7. OTel + LangSmith Trace Propagation

### Node → Node
`RunnableConfig` propagates automatically across `StateGraph` node boundaries. No manual work needed.

### Main graph → Worker subgraph
LangGraph 0.6 propagates the parent config into subgraph invocations. Verified in integration test `test_trace_parenthood.py`.

### Graph → MCP Server
Unchanged from feature 004: the `traceparent` header lives in `ctx.request_context.meta`, extracted via existing `_carrier(ctx)` helper in every MCP server's `tools.py`. See [AGENTS.md § Resolved Issues](../../AGENTS.md).

### Enabling LangSmith
Environment variables (no code change):
```
LANGCHAIN_TRACING_V2=true
LANGCHAIN_PROJECT=agentic-hub-006
LANGSMITH_API_KEY=...
```
LangGraph auto-detects and exports.

---

## 8. Fallback Option: Hand-Rolled Supervisor

If `langgraph-supervisor 0.1.x` breaks (API churn risk M in plan.md § 11), the fallback is a hand-rolled router node using LangGraph's `Send` primitive to dispatch to worker subgraphs. Documented for readiness:

```python
# apps/hub-backend/graph/supervisor_fallback.py
async def router_node(state) -> Command:
    decision = await llm.with_structured_output(SupervisorDecision).ainvoke(...)
    if state["handoff_count"] >= MAX_HANDOFFS_PER_TURN:
        return Command(goto="synthesis_node")
    return Command(
        goto=decision.next_worker,
        update={"handoff_count": state["handoff_count"] + 1},
        graph=Command.PARENT,   # supervisor is parent graph
    )
```

Cost of switching to fallback: ~2 days. Documented so the team can execute without redesign.

---

## 9. Deprecated/Avoided Patterns

| Pattern | Why avoided |
|--------|-------------|
| `AgentExecutor` from `langchain.agents` | Legacy; no LangGraph state integration |
| `initialize_agent()` | Removed from `langchain` core; replaced by `create_react_agent` |
| Free-form JSON parsing from LLM output | Always use `.with_structured_output()` |
| Global mutable state across nodes | State flows via typed `GraphState` only |
| `time.sleep`/blocking calls anywhere in graph | Would deadlock uvicorn event loop |
| `SqliteSaver` in production | Doesn't scale to multiple hub replicas |
| Silent LLM retries | All retries counted deterministically |

---

## 10. Reference Reading

- LangGraph docs: `langchain-ai.github.io/langgraph/how-tos/human_in_the_loop/`
- `langgraph-supervisor` README on PyPI
- `langgraph-checkpoint-postgres` README on PyPI
- LangGraph 0.6 release notes — `Command`, `interrupt`, `deferred` nodes
- MCP spec 2025-06-18 (unchanged tool contract for this feature)

---

## 11. Summary Decisions Table

| Concern | Decision |
|---------|----------|
| Persistence | `AsyncPostgresSaver` on existing PG 16 `hub` schema |
| HITL | LangGraph `interrupt()` + `Command(resume=...)` |
| Multi-agent | `langgraph-supervisor.create_supervisor` |
| Reasoning loop | Custom Pydantic-typed plan-and-execute per worker |
| Cross-system reasoning | `llm.with_structured_output(SynthesisFindings)` |
| Determinism | All caps, timeouts, retry limits in Python constants |
| Observability | Native OTel via LangGraph + optional LangSmith |
| Rollback | `HUB_MODE` env var → 6 reversible stages |
