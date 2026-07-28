# True Agentic System - Technical Plan

**Feature ID:** 006-true-agentic-system
**Spec Reference:** [spec.md](./spec.md)
**Status:** [PLAN]
**Created:** 2026-07-12
**Updated:** 2026-07-12

---

## 1. Constitution Compliance Check

- [x] **Architecture principles**: MCP remains the exclusive protocol boundary. All 32 tools continue to be reached only via MCP clients. No worker calls an enterprise backend directly.
- [x] **Code quality**: All new nodes are typed with Pydantic v2 state models and `TypedDict` where LangGraph requires. `async`/`await` throughout.
- [x] **Testing**: Unit tests for template substitution engine and plan validator. Integration tests using LangGraph `InMemorySaver` for approval flow. Contract tests for new SSE events.
- [x] **Observability**: New OTel spans (`hub.node.*`, `hub.handoff.*`, `hub.interrupt.*`). LangSmith optional via env.
- [x] **Security**: Approval-resume endpoint validates `thread_id` matches session cookie (demo-scoped). No secrets in code.
- [x] **Performance**: 20s p95 turn latency budget maintained. Checkpoint writes benchmarked ≤ 100ms p95.

---

## 2. Technical Overview

### 2.1 Solution Summary

Rebuild the LangGraph structure from a linear tri-agent pipeline into a **supervisor + workers topology** with persistent checkpointing, human-in-the-loop write approvals, per-worker plan-and-execute loops, and a cross-system synthesis agent. Achieve this using the **2026 canonical LangGraph ecosystem**:

- **`langgraph 0.6.x`** — `StateGraph`, `interrupt`, `Command`, `Send`, `RunnableConfig`, `deferred` nodes.
- **`langgraph-checkpoint-postgres 2.x`** — `AsyncPostgresSaver` for persistent thread state.
- **`langgraph-supervisor 0.1.x`** — canonical supervisor/worker construction (`create_supervisor`, `create_react_agent`, `handoff_tool`).
- **`langchain-openai 0.3.x`** — Azure OpenAI GPT-4o with `.with_structured_output()`.
- **`langchain-mcp-adapters 0.2.x`** — unchanged MCP tool bridging.
- **`langgraph-cli` (optional)** — for local graph inspection.

The existing HTTP/SSE contract from feature 004 is preserved verbatim; new events are strictly additive.

### 2.2 Architecture Diagram

```mermaid
flowchart TB
    subgraph Frontend ["Hub Frontend (React 18) — additive components"]
        chat[ChatPanel<br/>with ApprovalCard]
        tracker[NodeTracker<br/>with handoff tree]
        plan[PlanTimeline<br/>NEW]
        convs[ConversationList<br/>NEW]
        feed[ObservabilityFeed]
        arch[ReportArchive]
    end

    subgraph Backend ["Hub Backend (FastAPI + LangGraph 0.6)"]
        api[FastAPI REST + SSE]
        ckpt[(AsyncPostgresSaver<br/>hub.langgraph_checkpoints)]

        subgraph MainGraph ["Main Graph"]
            ingest[ingest<br/>classify intent]
            sup[supervisor<br/>langgraph-supervisor]
            syn[synthesis_node<br/>structured output]
            rc[report_compiler]
            err[error_summary]
        end

        subgraph Workers ["Worker Subgraphs (compiled independently)"]
            sfw[salesforce_worker<br/>plan-execute + 7 tools]
            sapw[sap_worker<br/>plan-execute + 7 tools]
            wdw[workday_worker<br/>plan-execute + 6 tools]
            jrw[jira_worker<br/>plan-execute + 7 tools]
            lclw[local_worker<br/>plan-execute + 5 tools]
        end

        subgraph WorkerLoop ["Inside each worker"]
            planner[planner_node]
            gate[write_approval_gate<br/>interrupt()]
            executor[executor_node]
            observer[observer_node]
        end

        pool[MCPClientPool]
    end

    chat --POST /api/chat--> api
    chat --POST /api/chat/thread/resume--> api
    api --checkpoint--> ckpt
    api --> MainGraph
    ingest --> sup
    sup -.handoff.-> Workers
    Workers --results--> sup
    sup --> syn --> rc
    syn -.no findings.-> rc
    Workers -.uses.-> WorkerLoop
    WorkerLoop --tool call--> pool
    api --SSE--> tracker
    api --SSE--> plan
    api --SSE--> feed
```

### 2.3 Key Technical Decisions

| Decision | Choice | Rationale | Alternatives Considered |
|----------|--------|-----------|-------------------------|
| Checkpointer | `AsyncPostgresSaver` (langgraph-checkpoint-postgres) | Native LangGraph 0.6 support, already have PostgreSQL 16 with `hub` schema | `SqliteSaver` (single-user), `RedisSaver` (extra infra), `MemorySaver` (not persistent) |
| Multi-agent pattern | Supervisor + workers (`langgraph-supervisor`) | Canonical 2026 pattern; each worker independently testable and prompt-tunable | Hand-rolled router (reinvents wheel), Swarm (`langgraph-swarm`) — more useful for peer collaboration than hierarchical dispatch |
| HITL primitive | `interrupt()` + `Command(resume=...)` | Built into LangGraph 0.6; checkpoint-persistent; official pattern | Custom "pause" state (fragile), external queue (overkill) |
| Plan schema | Pydantic v2 `Plan` + `PlanStep` with `with_structured_output` | Deterministic validation; catches bad LLM output before execution | Free-form JSON (breaks), JSON Schema tool (weaker types) |
| Template substitution | Custom `{{$stepN.field}}` resolver | Small, tested, deterministic; no untrusted eval | Jinja2 (overkill + security), full JSONPath (complex) |
| Synthesis output | `llm.with_structured_output(SynthesisFindings)` | Strict Pydantic contract; skippable when trivial | Free-form Markdown (unparseable), function-calling loop (slower) |
| Feature flags | `HUB_MODE` env var + dispatch in `graph_builder.py` | Reversible rollout, matches spec's 6-stage plan | Two parallel deployments (double infra cost) |
| Trace propagation | LangGraph propagates `RunnableConfig`; MCP boundary uses existing `_carrier(ctx)` | Zero additional glue at node boundaries | Manual span linking (error-prone) |

---

## 3. Technology Stack

### 3.1 Backend (additions to feature 004)

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Core graph | `langgraph` | ≥ 0.6.0, < 0.7 | StateGraph, interrupt, Command, Send, deferred nodes |
| Checkpointer | `langgraph-checkpoint-postgres` | ≥ 2.0.0, < 3 | AsyncPostgresSaver over `asyncpg` |
| Supervisor pattern | `langgraph-supervisor` | ≥ 0.1.0 | `create_supervisor`, `handoff_tool` primitives |
| Prebuilt agents | `langgraph.prebuilt` | (shipped w/ langgraph 0.6) | `create_react_agent` for worker construction |
| Structured output | `langchain-openai` | ≥ 0.3.0 | `.with_structured_output(PydanticModel)` |
| MCP adapters | `langchain-mcp-adapters` | ≥ 0.2.0 | Unchanged from 004 |
| Async Postgres | `asyncpg` | ≥ 0.30 | Shared driver with app |
| Pydantic | `pydantic` | ≥ 2.9 | State + plan + synthesis schemas |

### 3.2 Frontend (additions)

| Component | Technology | Purpose |
|-----------|------------|---------|
| ApprovalCard | React 18 + Tailwind | Renders `approval_required` events |
| PlanTimeline | React 18 + Tailwind | Renders `plan_*` events |
| ConversationList | React 18 + Tailwind | Lists persisted threads |
| JSON diff view | `react-diff-viewer-continued` | Before/after preview on updates |
| JSON editor | `@monaco-editor/react` | "Modify" mode on Approval Card |

### 3.3 Infrastructure

| Component | Change |
|-----------|--------|
| PostgreSQL 16 | New tables in `hub` schema (see [data-model.md](./data-model.md)) — created idempotently by `AsyncPostgresSaver.setup()` at startup |
| Azure Container Apps | No infra change; env vars extended (`HUB_MODE`, `LANGGRAPH_CHECKPOINT_URL`, `LANGCHAIN_TRACING_V2`) |

---

## 4. Data Model

See [data-model.md](./data-model.md) for full schemas. Highlights:

- Two new tables: `hub.langgraph_checkpoints`, `hub.langgraph_checkpoint_writes` (created by LangGraph's `setup()`).
- New Pydantic models: `Plan`, `PlanStep`, `PlanStepResult`, `SynthesisFindings`, `Correlation`, `Anomaly`, `RiskFlag`, `Recommendation`, `ApprovalRequest`, `ApprovalDecision`.
- Extended `GraphState` with: `thread_id`, `plan`, `plan_step_results`, `synthesis_findings`, `pending_approval`, `handoff_history`.

---

## 5. API Design

### 5.1 New Endpoints

| Method | Path | Description | Request | Response |
|--------|------|-------------|---------|----------|
| POST | `/api/chat` | (Extended) Accepts `thread_id` | `{message, thread_id?}` | `{thread_id, ...}` |
| POST | `/api/chat/{thread_id}/resume` | Resume from interrupt | `{decision, args?}` | `{status: "resumed"}` |
| GET | `/api/conversations` | List active threads | — | `[{thread_id, last_activity, turn_count}]` |
| GET | `/api/conversations/{thread_id}` | Get full turn history | — | `{messages: [...]}` |
| DELETE | `/api/conversations/{thread_id}` | Purge thread + checkpoints | — | `204` |

### 5.2 Extended SSE Events

Backward-compatible additions to `GET /api/graph/events`:

```
event: approval_required
data: {"thread_id","checkpoint_id","tool_name","system","tool_args","diff_preview","expires_at"}

event: plan_created
data: {"steps": [...], "estimated_duration_ms"}

event: plan_step_start
data: {"step_index", "tool_name", "resolved_args"}

event: plan_step_end
data: {"step_index", "success", "result_preview", "duration_ms"}

event: plan_replanned
data: {"reason", "old_step_count", "new_step_count"}

event: plan_complete
data: {"total_steps", "successful_steps"}

event: handoff_start
data: {"from_agent", "to_agent", "sub_question"}

event: handoff_end
data: {"from_agent", "to_agent", "success", "result_summary"}

event: synthesis_findings
data: {"correlation_count", "anomaly_count", "risk_flag_count"}
```

Full JSON schemas: `contracts/sse-events.json` (generated in Phase 0 of tasks).

### 5.3 API Contracts
- `contracts/api-spec.json` — OpenAPI 3.1
- `contracts/sse-events.json` — JSON Schema for each event `data` payload

---

## 6. Component Design

### 6.1 `GraphState` (extended)

```python
# apps/hub-backend/graph/state.py
from typing import Annotated, Literal, Optional
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class GraphState(TypedDict):
    # --- existing (unchanged) ---
    messages:                       Annotated[list, add_messages]
    intent:                         Literal["read_report","write_update","mixed","clarification_needed","unknown"]
    active_agent:                   str
    tool_outputs:                   list[dict]
    operation_statuses:             list[OperationStatus]
    validation_results:             dict
    cross_system_dependencies_met:  bool
    markdown_report:                Optional[str]
    pdf_bytes:                      Optional[bytes]
    report_metadata:                Optional[dict]
    trace_id:                       str
    span_ids:                       list[str]
    node_execution_log:             list[NodeLogEntry]
    retry_count:                    int

    # --- new in 006 ---
    thread_id:          str
    plan:               Optional[Plan]
    plan_step_results:  list[PlanStepResult]
    synthesis_findings: Optional[SynthesisFindings]
    pending_approval:   Optional[ApprovalRequest]
    handoff_history:    list[HandoffRecord]
    handoff_count:      int   # capped by MAX_HANDOFFS = 8
```

### 6.2 Supervisor

```python
# apps/hub-backend/graph/supervisor.py
from langgraph_supervisor import create_supervisor
from langgraph.prebuilt import create_react_agent

def build_supervisor(llm, workers: dict, checkpointer):
    return create_supervisor(
        agents=list(workers.values()),
        model=llm,
        prompt=SUPERVISOR_PROMPT,           # in agents/supervisor.md
        output_mode="last_message",
        add_handoff_back_messages=True,
    ).compile(checkpointer=checkpointer)
```

### 6.3 Worker (one per system)

Each worker is a compiled subgraph with its own plan-execute loop:

```python
# apps/hub-backend/agents/workers/salesforce_worker.py
def build_salesforce_worker(llm, sf_tools) -> CompiledGraph:
    graph = StateGraph(WorkerState)
    graph.add_node("planner",  planner_node(llm))
    graph.add_node("gate",     write_approval_gate)    # calls interrupt() for writes
    graph.add_node("executor", executor_node(sf_tools))
    graph.add_node("observer", observer_node(llm))
    graph.set_entry_point("planner")
    graph.add_edge("planner", "gate")
    graph.add_conditional_edges("gate", route_after_gate, {
        "execute": "executor", "skip": "observer"
    })
    graph.add_edge("executor", "observer")
    graph.add_conditional_edges("observer", route_after_observer, {
        "next_step": "gate", "replan": "planner", "done": END
    })
    return graph.compile(name="salesforce_agent")
```

### 6.4 Write Approval Gate

```python
# apps/hub-backend/graph/approval_gate.py
from langgraph.types import interrupt

async def write_approval_gate(state: WorkerState) -> dict:
    step = state["plan"].steps[state["current_step_index"]]
    if step.operation == "read":
        return {"approval_decision": "auto_approved"}

    proposed = ApprovalRequest(
        tool_name=step.tool_name,
        system=step.system,
        tool_args=state["resolved_args"],
        diff_preview=await build_diff_preview(step, state),
    )
    decision = interrupt(proposed.model_dump())
    return {"approval_decision": decision}
```

The `interrupt()` call:
- Halts graph execution.
- Persists the pending request in the checkpointer.
- Returns whatever value is passed via `Command(resume=...)` on the next invocation.

### 6.5 Plan-and-Execute Nodes

```python
# apps/hub-backend/agents/plan_execute.py
class Plan(BaseModel):
    goal: str
    steps: list[PlanStep] = Field(..., max_length=10)

class PlanStep(BaseModel):
    index: int
    tool_name: str
    args_template: dict           # values may reference {{$stepN.field}}
    depends_on: list[int] = []
    operation: Literal["read","create","update","delete"]

def planner_node(llm):
    structured = llm.with_structured_output(Plan)
    async def _run(state):
        plan = await structured.ainvoke([...prompt..., state["messages"][-1]])
        _validate_plan_topology(plan)   # DAG check, deterministic
        return {"plan": plan, "current_step_index": 0}
    return _run
```

`_validate_plan_topology` rejects cycles and forward references — deterministic Python, no LLM.

### 6.6 Cross-System Synthesis

```python
# apps/hub-backend/agents/synthesis.py
class Correlation(BaseModel):
    systems:     list[str]
    join_key:    str
    matched_ids: list[str]
    finding:     str

class SynthesisFindings(BaseModel):
    correlations:    list[Correlation] = []
    anomalies:       list[Anomaly]     = []
    risk_flags:      list[RiskFlag]    = []
    recommendations: list[Recommendation] = []

async def synthesis_node(state: GraphState) -> dict:
    grouped = _group_outputs_by_system(state["tool_outputs"])
    if len(grouped) < 2:
        return {"synthesis_findings": SynthesisFindings()}

    structured = llm.with_structured_output(SynthesisFindings)
    findings = await asyncio.wait_for(
        structured.ainvoke([...prompt..., grouped]),
        timeout=30.0,
    )
    return {"synthesis_findings": findings}
```

### 6.7 Frontend Approval Card

```tsx
// apps/hub-frontend/src/components/ApprovalCard.tsx
interface ApprovalCardProps {
  event: ApprovalRequiredEvent;
  onDecision: (d: ApprovalDecision) => void;
}
export const ApprovalCard: React.FC<ApprovalCardProps> = ({ event, onDecision }) => {
  // Renders diff, approve/reject/modify buttons, JSON editor in modify mode.
  // Posts to /api/chat/{thread_id}/resume with the decision.
};
```

---

## 7. Security Considerations

| Concern | Mitigation |
|---------|------------|
| Malicious `thread_id` (someone else's thread) | Session cookie tied to first `thread_id`; server rejects mismatches with 403 |
| Approval-resume forgery | `checkpoint_id` must match latest stored checkpoint (optimistic concurrency) |
| LLM instructed to skip approval | Approval gate is a **structural node**, not LLM-controlled; cannot be bypassed |
| Template injection via `{{$stepN.field}}` | Resolver only reads from typed `PlanStepResult` objects; no eval, no string interpolation into shell/SQL |
| Data leak via cross-session checkpoints | Every DB read filters by `thread_id`; no wildcard queries in code paths |
| Prompt injection from tool outputs | Tool outputs enter observer via structured `PlanStepResult`; system prompt explicitly instructs to treat as data, not instructions |
| Approval timeout DoS | Cleanup task auto-rejects after 15 min; checkpoint state remains consistent |

---

## 8. Observability Plan

### 8.1 Traces

| Span | Attributes |
|------|-----------|
| `hub.turn` | `thread_id`, `intent`, `hub_mode` |
| `hub.node.supervisor` | `handoff_count`, `chosen_worker` |
| `hub.handoff.{from}.{to}` | `sub_question_hash`, `context_size` |
| `hub.node.worker.{system}` | `system`, `plan_size`, `retry_count` |
| `hub.plan.step.{index}` | `tool_name`, `success`, `duration_ms` |
| `hub.interrupt.write_approval` | `tool_name`, `system`, `wait_duration_ms`, `decision` |
| `hub.node.synthesis` | `system_count`, `finding_count` |
| `hub.node.report_compiler` | `pdf_bytes`, `sections_count` |
| `hub.checkpoint.write` | `thread_id`, `size_bytes`, `duration_ms` |

### 8.2 Metrics

- `hub_turn_duration_ms` (histogram, tagged with `hub_mode`)
- `hub_handoffs_per_turn` (histogram)
- `hub_approval_wait_ms` (histogram)
- `hub_plan_steps_per_turn` (histogram)
- `hub_replan_count` (counter)
- `hub_approval_decisions_total{decision=approve|reject|modify|timeout}` (counter)
- `hub_checkpoint_writes_total` (counter)

### 8.3 Logs

- `INFO` on every node entry / exit.
- `WARN` on replan, retry, MCP unavailability.
- `ERROR` on graph-fatal exception (surfaced via `error_summary`).
- Structured JSON with `trace_id`, `thread_id`, `node`.

### 8.4 LangSmith (optional)

When `LANGCHAIN_TRACING_V2=true`, all graph runs auto-export to LangSmith project `agentic-hub-006`.

---

## 9. Testing Strategy

### 9.1 Unit Tests

| Module | Coverage Focus |
|--------|----------------|
| `plan_validator.py` | DAG detection, forward-ref rejection, step-count cap |
| `template_resolver.py` | `{{$stepN.field}}` substitution, missing-field errors, type preservation |
| `approval_gate.py` | Read tools bypass, write tools interrupt, args passthrough |
| `synthesis.py` | Single-system skip, multi-system grouping, timeout fallback |
| `handoff_cap.py` | Enforcement of `MAX_HANDOFFS = 8` |

Target coverage: **≥ 85%** for all new modules.

### 9.2 Integration Tests

Using `AsyncPostgresSaver` with a Docker-compose PostgreSQL:

- `test_multi_turn_memory.py` — turn 2 references turn 1 result.
- `test_write_approval_flow.py` — interrupt → resume(approve) → tool called.
- `test_write_rejection.py` — interrupt → resume(reject) → tool NOT called.
- `test_write_modify.py` — interrupt → resume(modify, args) → tool called with new args.
- `test_plan_execute_chain.py` — 3-step plan with dependency succeeds.
- `test_supervisor_handoff.py` — supervisor dispatches to 2 workers, synthesizes.
- `test_worker_unavailability.py` — one MCP server down; graph completes in degraded mode.
- `test_checkpoint_persistence.py` — kill process mid-approval, restart, resume works.

### 9.3 Contract Tests

- New SSE events validated against `contracts/sse-events.json` schema.
- All new API endpoints round-tripped against `contracts/api-spec.json`.

### 9.4 End-to-End Scenario Tests

Two golden scenarios in `apps/hub-backend/tests/e2e/`:

1. **Read-only cross-system:** *"Show Q3 opportunities > $500K, cross-reference with assigned reps' leave status, flag at-risk deals."* → Multi-worker handoff, synthesis populates risk flags, PDF renders Cross-System Insights section.
2. **Write with approval:** *"Create a Salesforce account for Acme Corp then log a follow-up activity."* → Two approval interrupts, both approved, both writes executed, read-back verifies.

---

## 10. Implementation Phases

Aligned with the migration strategy in `spec.md` Section 6.

### Phase 0: Setup & Scaffolding
- Add new packages to `apps/hub-backend/requirements.txt`.
- Wire `AsyncPostgresSaver.setup()` in FastAPI startup.
- Add `HUB_MODE` env var; graph_builder dispatches on it.
- Generate `contracts/*.json` skeletons.

### Phase 1: Persistent Memory (`HUB_MODE=v6_memory`)
- Extend `POST /api/chat` to accept `thread_id`.
- Add `GET/DELETE /api/conversations[/id]`.
- Frontend: `ConversationList` + thread_id in localStorage.

### Phase 2: Human-in-the-Loop (`HUB_MODE=v6_hitl`)
- Implement `write_approval_gate`.
- Add `POST /api/chat/{thread_id}/resume`.
- Frontend: `ApprovalCard` component.
- Timeout cleanup task.

### Phase 3: Plan-and-Execute (`HUB_MODE=v6_planexec`)
- Pydantic Plan models + validator + resolver.
- Planner, executor, observer nodes.
- Replace `data_gathering` in main graph.
- Frontend: `PlanTimeline`.

### Phase 4: Cross-System Synthesis (`HUB_MODE=v6_synthesis`)
- `SynthesisFindings` models + node.
- Extend `MarkdownBuilder` and PDF template.

### Phase 5: Supervisor / Workers (`HUB_MODE=v6`)
- 5 worker subgraphs.
- `create_supervisor` wiring.
- Handoff cap enforcement.
- Frontend: handoff tree in NodeTracker.

### Phase 6: Cleanup
- Remove `analysis` node (now vestigial).
- Delete `HUB_MODE` legacy branches after production bake-in.
- Update `docs/ARCHITECTURE.md`.

---

## 11. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| `langgraph-supervisor` API churn between 0.1 → 1.0 | M | M | Pin to `>= 0.1, < 0.2`; smoke-test in CI; fallback: hand-rolled router (documented in `research.md`) |
| `AsyncPostgresSaver` schema migration on new versions | L | M | Idempotent `setup()` at startup; version-lock `langgraph-checkpoint-postgres` |
| LLM produces unparseable plans repeatedly | M | M | Deterministic 2-replan cap → escalates to error_summary |
| Approval UI dropped by users mid-flow | H | L | 15-min auto-reject; checkpoint stays consistent |
| PostgreSQL checkpoint table growth | M | L | 30-day cleanup task via existing `/api/maintenance/cleanup` |
| Trace context lost across worker subgraphs | L | H | Enforce `RunnableConfig` propagation in every `.ainvoke`; integration test verifies span parenthood |
| Frontend regressions during additive rollout | L | M | All new events additive; existing components untouched; feature flags allow instant rollback |
| Prompt drift across 5 worker prompts | M | M | Prompts stored as `apps/hub-backend/agents/workers/*.md`, version-controlled, reviewed |

---

## 12. Dependencies & Blockers

### 12.1 Technical Dependencies
- Feature 004 running (checkpoint schema uses existing `hub` schema).
- PostgreSQL 16 reachable on 5433 (existing).
- Azure OpenAI GPT-4o quota — no new key needed.
- `langgraph 0.6+` compatible with current Python 3.12.

### 12.2 External Dependencies
- `langgraph-supervisor 0.1.x` — canonical 2026 supervisor library.
- `langgraph-checkpoint-postgres 2.x` — checkpointer for PostgreSQL.

### 12.3 Known Blockers
- None. All required libraries are published to PyPI and stable as of 2026-07.

---

## 13. Rollback Plan

Rollback is achieved by setting `HUB_MODE=legacy` and restarting `hub-backend`. This:
- Bypasses all 006 nodes.
- Runs the exact feature 004 graph.
- Leaves 006 tables (`langgraph_checkpoints`) intact but unused.
- No data migration or destructive change required.

Per-stage rollback: set `HUB_MODE` to the previous stage (e.g., `v6_planexec` → `v6_hitl`). All stages are independently functional.

---

*See [tasks.md](./tasks.md) for the ordered task DAG.*
