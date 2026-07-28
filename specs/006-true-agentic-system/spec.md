# True Agentic System - Specification

**Feature ID:** 006-true-agentic-system
**Status:** [SPEC]
**Created:** 2026-07-12
**Updated:** 2026-07-12

---

## 1. Overview

### 1.1 Purpose
Evolve the existing tri-agent LangGraph Hub (feature 004) from a single-pass, LLM-augmented report pipeline into a **truly agentic enterprise system**: multi-turn, plan-and-execute, cross-system reasoning, human-in-the-loop write approval, and supervisor/worker sub-agents — while preserving the deterministic control-flow guarantees that make LangGraph enterprise-viable.

### 1.2 Background
Feature 004 delivered a working tri-agent workflow, but analysis (see conversation dated 2026-07-10) revealed it operates as a **deterministic pipeline with LLM augmentation at the edges** rather than a genuinely agentic system:

- The workflow is a fixed state machine — the LLM never decides the next node.
- The analysis node's LLM validation was so unreliable it was short-circuited by a hard `if` in [router.py](../../apps/hub-backend/graph/router.py) — a deterministic rule replaced the "agentic" decision.
- 32 tools are statically enumerated at startup; the agent has no dynamic discovery.
- Tool outputs are never chained — every tool call is made from the original user message, so no multi-hop reasoning is possible.
- Every chat turn starts a fresh graph execution with no memory of prior turns.
- Write operations execute immediately with no human approval gate.
- One `data_gathering` agent handles all 32 tools with a single generic prompt — no domain specialization.

At the same time, enterprises adopting agentic AI in 2026 expect **deterministic orchestration** (audit trails, retries, rollback, approval gates). LangGraph's nodes, conditional edges, checkpointers, and `interrupt()` primitives are precisely the tools for this. The right architecture is **deterministic structure + LLM reasoning inside nodes** — not chaos, and not templates.

### 1.3 Goals
- Add **persistent multi-turn memory** via `AsyncPostgresSaver` (LangGraph 0.6 checkpointing).
- Add **human-in-the-loop approval gates** for every write tool using LangGraph `interrupt()` / `Command(resume=...)`.
- Replace the one-shot `data_gathering` node with a **plan-and-execute loop** (planner → executor → observer) that chains tool outputs across steps.
- Add a **cross-system synthesis agent** that joins results across Salesforce, SAP, Workday, Jira, and Local data using structured reasoning.
- Introduce a **supervisor / worker multi-agent topology** using `langgraph-supervisor` — one domain-specialized worker per enterprise system.
- Preserve full **OpenTelemetry trace propagation** and **W3C `traceparent` continuity** through all new nodes and sub-graphs.
- Maintain **backward compatibility** with feature 004 SSE contract for the frontend during migration.

### 1.4 Non-Goals
- Replacing the 4 simulated enterprise systems (Salesforce, SAP, Workday, Jira) — they stay as-is.
- Replacing the 5 MCP servers or their tool contracts — MCP remains the sole protocol boundary.
- Authentication / multi-tenancy — remains a demo (SSO is out of scope for this feature).
- Migrating away from FastAPI, React, PostgreSQL, or xhtml2pdf.
- Model provider swap (stays on Azure OpenAI GPT-4o).
- Report scheduling / cron / event-triggered runs.

---

## 2. User Stories

### US-006-01: Persistent Multi-Turn Conversations
**As a** business user
**I want** the agent to remember prior turns in my conversation
**So that** I can ask follow-up questions like "now break that down by region" without repeating context

#### Acceptance Criteria
- [ ] Every browser session establishes a `thread_id` (UUID) persisted in `localStorage`.
- [ ] Frontend sends `thread_id` with every `POST /api/chat` request.
- [ ] Backend uses `AsyncPostgresSaver` (from `langgraph-checkpoint-postgres`) with `configurable={"thread_id": ...}`.
- [ ] Reloading the browser restores conversation history from the checkpointer.
- [ ] User can start a new conversation via UI action → generates a new `thread_id`.
- [ ] Checkpoints stored in `hub.langgraph_checkpoints` schema (see [data-model.md](./data-model.md)).
- [ ] Turn 2 query like *"now filter that by industry = Manufacturing"* correctly references Turn 1's result set.
- [ ] Checkpoint retention: 30 days rolling window, cleaned by existing `/api/maintenance/cleanup`.

#### Edge Cases
- Corrupt / missing thread_id → server generates a fresh one and returns it in response.
- Two tabs sharing the same thread_id → last-writer-wins with `checkpoint_id` optimistic concurrency.
- Very long conversations → summarization node collapses old messages after 20 turns.

---

### US-006-02: Human-in-the-Loop Write Approval
**As a** compliance-conscious enterprise operator
**I want** every proposed write (create/update) to be shown to me for approval before execution
**So that** the agent cannot mutate CRM, ERP, HRM, or PM data without human oversight

#### Acceptance Criteria
- [ ] Before invoking any tool whose `operation ∈ {create, update, delete}`, the graph calls `interrupt({ "type": "approval_required", "proposed_action": ... })`.
- [ ] SSE stream emits `approval_required` event with: `tool_name`, `tool_args`, `system`, `diff_preview`, `thread_id`, `checkpoint_id`.
- [ ] Frontend renders an **Approval Card** in ChatPanel showing:
  - Human-readable summary ("Create Salesforce account 'Acme Corp' with revenue $2.5M")
  - Full args in a collapsible JSON block
  - Buttons: **Approve**, **Reject**, **Modify** (opens JSON editor pre-filled with args)
- [ ] New endpoint: `POST /api/chat/{thread_id}/resume` with body `{ decision: "approve"|"reject"|"modify", args?: dict }` uses `graph.ainvoke(Command(resume=...), config)`.
- [ ] Reject → graph continues via a `rejected_writes` branch that logs the rejection in `operation_statuses` and skips the tool.
- [ ] Modify → the modified args are used for the write call.
- [ ] Approval decisions are persisted as part of the checkpoint (audit trail).
- [ ] Reads (`operation == "read"`) and `ping` operations are **never** interrupted.
- [ ] All 13 existing write tools across 4 MCP servers are gated (see registry in [ARCHITECTURE.md](../../docs/ARCHITECTURE.md#3-mcp-tool-registry)).

#### Edge Cases
- User closes the tab mid-approval → next visit restores the pending interrupt from the checkpoint and shows the card again.
- Approval timeout → after 15 minutes without decision, graph auto-rejects and emits `agent_message` explaining the timeout.
- Concurrent approvals in two tabs → second tab receives `checkpoint_stale` error.

---

### US-006-03: Plan-and-Execute Multi-Step Reasoning
**As a** business user asking a complex question
**I want** the agent to plan a sequence of tool calls and use the output of each step to decide the next
**So that** queries requiring intermediate data (e.g., "for each opportunity, look up the assigned rep") can be answered correctly

#### Acceptance Criteria
- [ ] The `data_gathering` node is replaced with a `plan_and_execute` subgraph containing:
  - `planner_node` — LLM produces a structured `Plan` (JSON with ordered `steps`, each with `tool_name`, `args_template`, `depends_on`).
  - `executor_node` — executes one step at a time, substituting `{{$0.result[*].employee_id}}`-style templates from prior step outputs.
  - `observer_node` — after each step, LLM evaluates whether the plan is on track, complete, or needs replan.
  - Conditional edges: `observer → executor` (next step), `observer → planner` (replan, max 2 replans), `observer → END` (plan complete).
- [ ] The `Plan` schema is Pydantic-validated (no free-form JSON).
- [ ] Steps have a hard cap: **max 10 steps per plan**; enforced deterministically, not by LLM.
- [ ] Every executed step produces a `PlanStepResult` entry in state.
- [ ] Failed step → observer decides: retry step (max 2×), skip step, or replan.
- [ ] Query *"For each Q3 opportunity > $500K, find the assigned rep and check if they are on Workday leave"* MUST produce a plan with ≥3 steps and correctly chain outputs.
- [ ] SSE emits new events: `plan_created`, `plan_step_start`, `plan_step_end`, `plan_replanned`, `plan_complete`.

#### Edge Cases
- Circular dependency in plan → validation rejects, planner asked to fix.
- Step template references non-existent prior step field → validation error, replan.
- LLM produces >10 steps → truncate + emit warning event.

---

### US-006-04: Cross-System Synthesis Agent
**As a** business user
**I want** insights that span multiple enterprise systems joined by shared identifiers
**So that** I can answer questions no single-system report could ("Which Salesforce opportunities are blocked by open Jira bugs and stalled because the assigned rep is on leave?")

#### Acceptance Criteria
- [ ] New `synthesis_node` runs after all plan steps are complete and before `report_compiler`.
- [ ] Synthesis agent has access to all `tool_outputs` grouped by `system` in state.
- [ ] Synthesis agent produces a structured `SynthesisFindings` object:
  ```python
  {
    "correlations":    list[Correlation],   # cross-system joins found
    "anomalies":       list[Anomaly],       # values outside expected range
    "risk_flags":      list[RiskFlag],      # e.g. "3 opportunities blocked"
    "recommendations": list[Recommendation] # optional next actions
  }
  ```
- [ ] `report_compiler` renders a dedicated **"Cross-System Insights"** section in the PDF when `SynthesisFindings` is non-empty.
- [ ] Synthesis is skipped for single-system queries (only one distinct `system` in `tool_outputs`).
- [ ] Synthesis uses **structured output** (`llm.with_structured_output(SynthesisFindings)`) — no free-form JSON parsing.

#### Edge Cases
- No shared identifiers between systems → synthesis returns empty findings; PDF omits the section.
- Synthesis LLM call times out (30s cap) → node returns empty findings with warning, does NOT fail the graph.

---

### US-006-05: Supervisor / Worker Multi-Agent Topology
**As a** developer maintaining domain logic
**I want** each enterprise system handled by its own specialized worker agent with its own system prompt and tool subset
**So that** prompt engineering, tool descriptions, and business rules can evolve per domain without regressions

#### Acceptance Criteria
- [ ] `plan_and_execute` is replaced by a **supervisor + workers** topology built with `langgraph-supervisor` (`create_supervisor(...)`).
- [ ] Five worker agents, each a compiled subgraph:
  - `salesforce_agent` — 7 Salesforce tools + CRM-specific system prompt
  - `sap_agent` — 7 SAP tools + procurement/inventory prompt
  - `workday_agent` — 6 Workday tools + HR/leave/payroll prompt
  - `jira_agent` — 7 Jira tools + PM/sprint prompt
  - `local_agent` — 5 Local tools + internal-data prompt
- [ ] Supervisor uses `handoff_tool` primitives to dispatch to a worker with a scoped sub-question.
- [ ] Each worker runs its own internal plan-and-execute loop (from US-006-03) scoped to its tools.
- [ ] Workers return results to supervisor; supervisor decides whether more workers need to be called or synthesis is ready.
- [ ] Supervisor is capped at **max 8 handoffs per user turn** (deterministic, not LLM).
- [ ] SSE emits `handoff_start` and `handoff_end` events with `from_agent`, `to_agent`, `sub_question`.
- [ ] Node Tracker UI renders the supervisor→worker call tree.

#### Edge Cases
- Worker returns empty result → supervisor may retry with rephrased sub-question (max 1×) or hand off to another worker.
- Handoff cap reached → supervisor forces synthesis with what it has.
- Worker's MCP server is down → supervisor marks that domain as "unavailable" and continues (existing degraded-mode principle).

---

### US-006-06: Backward-Compatible Frontend & SSE Contract
**As a** frontend developer
**I want** the migration to true-agentic architecture to be non-breaking
**So that** existing components continue to work and new features are additive

#### Acceptance Criteria
- [ ] All existing SSE events (`node_start`, `node_end`, `tool_result`, `tool_error`, `report_ready`, `agent_message`) remain emitted.
- [ ] New SSE events (`approval_required`, `plan_*`, `handoff_*`) use additive, distinct `event` names.
- [ ] `POST /api/chat` accepts optional `thread_id`; when omitted, backend generates and returns one.
- [ ] Existing endpoints (`/api/health`, `/api/reports`, `/api/reports/{id}/download`, `/api/graph/events`) remain unchanged in contract.
- [ ] Frontend components `NodeTracker`, `ObservabilityFeed`, `ReportArchive` continue to work without changes.
- [ ] New components (`ApprovalCard`, `PlanTimeline`, `ConversationList`) are additive.

---

## 3. Functional Requirements

### 3.1 Persistence & State

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-101 | LangGraph `AsyncPostgresSaver` wired as graph checkpointer | Must | `langgraph-checkpoint-postgres` |
| FR-102 | `thread_id` required in `configurable` for every graph invocation | Must | UUID v4 |
| FR-103 | `hub.langgraph_checkpoints` and `hub.langgraph_checkpoint_writes` tables created via LangGraph's `setup()` | Must | Idempotent |
| FR-104 | Conversation summarization node after every 20 turns | Should | Prevents context window overflow |
| FR-105 | New endpoint `GET /api/conversations` lists thread_ids with last activity | Must | Powers ConversationList component |
| FR-106 | New endpoint `DELETE /api/conversations/{thread_id}` purges checkpoints for a thread | Should | User-initiated deletion |

### 3.2 Human-in-the-Loop

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-201 | `write_approval_node` wraps every write tool call | Must | Uses `interrupt(...)` |
| FR-202 | Approval decisions persisted in checkpoint via `Command(resume=...)` | Must | Full audit trail |
| FR-203 | `POST /api/chat/{thread_id}/resume` endpoint | Must | Handles approve/reject/modify |
| FR-204 | Approval timeout (15 min) triggers auto-reject | Must | Enforced by cleanup task |
| FR-205 | Read tools never trigger approval | Must | Determined by tool-registry metadata |
| FR-206 | Diff preview shows current vs. proposed for updates | Should | Requires pre-flight read |

### 3.3 Plan-and-Execute

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-301 | Pydantic `Plan` and `PlanStep` models with strict validation | Must | Reject bad plans |
| FR-302 | Template substitution engine for `{{$stepN.field}}` references | Must | Deterministic, tested |
| FR-303 | Hard cap: 10 steps per plan, 2 replans per turn | Must | Guards against LLM runaways |
| FR-304 | Observer uses structured output (`with_structured_output`) | Must | No free-form JSON |
| FR-305 | Every step wrapped in OTel span `hub.plan.step.{index}` | Must | Full observability |

### 3.4 Cross-System Synthesis

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-401 | `synthesis_node` receives grouped tool_outputs by system | Must | Groups deterministically |
| FR-402 | Uses `llm.with_structured_output(SynthesisFindings)` | Must | Pydantic-typed output |
| FR-403 | Skipped when only one system was queried | Must | Router logic, not LLM |
| FR-404 | Findings rendered as new PDF section by `MarkdownBuilder` | Must | Backward-compatible template |
| FR-405 | 30-second hard timeout with graceful empty-findings fallback | Must | `asyncio.wait_for` |

### 3.5 Supervisor / Workers

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-501 | 5 worker subgraphs, one per MCP system | Must | Independent compilation |
| FR-502 | Supervisor built via `langgraph-supervisor.create_supervisor` | Must | 2026 canonical API |
| FR-503 | Max 8 handoffs per user turn | Must | Deterministic cap |
| FR-504 | Handoff arguments include `sub_question` and `context` | Must | Typed via Pydantic |
| FR-505 | Worker unavailability (MCP down) skips that domain | Must | Existing degraded-mode principle |
| FR-506 | Each worker has its own system prompt in `apps/hub-backend/agents/workers/*.md` | Must | Prompts as code artifacts |

### 3.6 Observability

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-601 | Every new node emits OTel span with `hub.node.<name>` naming | Must | |
| FR-602 | Supervisor handoffs emit span `hub.handoff.<from>.<to>` | Must | |
| FR-603 | Approval waits emit span `hub.interrupt.write_approval` with duration | Must | |
| FR-604 | New SSE events documented in `contracts/sse-events.json` | Must | See plan.md |
| FR-605 | LangSmith tracing enabled via `LANGCHAIN_TRACING_V2=true` env var | Should | Optional |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-101 | Performance | End-to-end turn latency ≤ 20s for a 3-step plan (excluding approval wait time). |
| NFR-102 | Performance | Checkpoint write ≤ 100ms p95 on `hub.langgraph_checkpoints`. |
| NFR-103 | Reliability | Approval interrupts must survive backend restart (persisted in checkpointer). |
| NFR-104 | Reliability | Plan execution recovers from single tool failure without aborting the whole turn. |
| NFR-105 | Determinism | All caps (10 steps, 2 replans, 8 handoffs, 3 gathering retries, 15-min approval timeout) enforced by code, never by LLM. |
| NFR-106 | Auditability | Every write tool invocation is preceded by an approval record in checkpoint state — no exceptions. |
| NFR-107 | Observability | Distributed trace spans a user turn end-to-end: browser → API → supervisor → workers → MCP → backends. |
| NFR-108 | Security | Approval-resume endpoint validates `thread_id` ownership (session-scoped for demo; SSO in a future feature). |
| NFR-109 | Migration | Feature 004 must remain runnable in "legacy mode" via env flag `HUB_MODE=legacy` for A/B comparison during rollout. |
| NFR-110 | UX | Approval Card must render within 200ms of receiving `approval_required` SSE event. |

---

## 5. Dependencies

### 5.1 Depends On
- 001-architecture (system topology, ADRs)
- 003-mcp-servers (all 32 MCP tools remain the sole enterprise interface)
- 004-agentic-hub (existing FastAPI hub, LangGraph scaffolding, PDF pipeline)

### 5.2 Depended By
- 005-azure-deployment (must be updated to include checkpointer schema migration and new endpoints)

---

## 6. Migration Strategy

Rollout is **incremental, feature-flagged, and reversible**:

| Stage | Env Flag | Activated Features | Fallback |
|-------|----------|--------------------|----------|
| 0 | `HUB_MODE=legacy` | Existing 004 pipeline unchanged | N/A |
| 1 | `HUB_MODE=v6_memory` | + PostgresSaver + thread_id | Legacy |
| 2 | `HUB_MODE=v6_hitl` | + write approvals | Stage 1 |
| 3 | `HUB_MODE=v6_planexec` | + plan-and-execute | Stage 2 |
| 4 | `HUB_MODE=v6_synthesis` | + cross-system synthesis | Stage 3 |
| 5 | `HUB_MODE=v6` (default) | + supervisor/workers | Stage 4 |

Each stage is independently verifiable and can be rolled back via env var without code changes.

---

## 7. Out of Scope

Explicitly excluded from this feature (defer to future specs):
- **Authentication / RBAC** — approval endpoint is session-scoped only.
- **Real-time collaboration** — two users editing the same thread.
- **Long-running / async plans** — plans finish within one HTTP turn (interrupts pause but do not "queue" work).
- **Plan editing UI** — user can approve/reject/modify writes, but cannot edit the plan itself mid-execution.
- **Fine-tuned domain models** — workers use GPT-4o with different system prompts, not different fine-tuned checkpoints.
- **Vector memory / RAG** — semantic retrieval of prior turns is deferred.
- **Streaming token output** — responses stream at the event level (SSE), not at the token level.

---

## 8. Open Questions

| # | Question | Owner | Status | Resolution |
|---|----------|-------|--------|------------|
| Q1 | Should `langgraph-supervisor` or hand-rolled router be used for supervisor? | Architect | Resolved | Use `langgraph-supervisor` — canonical 2026 API, matches constitution's "prefer official libraries" principle. |
| Q2 | Where to store `thread_id`: cookie or `localStorage`? | Frontend | Resolved | `localStorage` — simpler for demo, no CSRF concerns since no auth. |
| Q3 | How many turns before summarization? | Product | Resolved | 20 turns — balances context freshness vs. cost. |
| Q4 | Should the plan be editable by user? | UX | Open | Deferred to future feature; too much UI complexity for this iteration. |
| Q5 | Show approval diff even for creates (no "before" state)? | UX | Resolved | Show only "proposed" for creates; show before/after diff for updates. |
| Q6 | Include Jira write tools in read-back verification map? | Backend | Resolved | No — Jira reads require `project_key`/`issue_key`; excluding matches existing feature 004 behavior. |

---

## 9. Clarifications

*Section updated by `/speckit.clarify` command.*

### Session: 2026-07-12
- **Q:** Should the new supervisor/worker topology REPLACE the tri-agent (`data_gathering → analysis → report_compiler`) or wrap it?
  **A:** Replace `data_gathering`. `analysis` becomes vestigial and is removed (its short-circuit already made it a no-op). `report_compiler` is retained but now consumes both `tool_outputs` and `synthesis_findings`. See US-006-04 and US-006-05.

- **Q:** How do approvals interact with plan-and-execute retries?
  **A:** A rejected write terminates that plan step. The observer decides whether to replan without the write or skip and continue. Retries never re-issue an approved-then-executed write.

- **Q:** What is the checkpoint policy on approval timeout?
  **A:** Timeout fires an auto-reject `Command(resume={"decision": "reject", "reason": "timeout"})`, so the checkpoint remains consistent and the graph completes cleanly.

- **Q:** How is `traceparent` propagated across LangGraph node boundaries in a subgraph (worker)?
  **A:** Worker subgraphs inherit the parent graph's `RunnableConfig`; OTel context propagates automatically via LangSmith's `@traceable` decorator. Explicit `ctx.request_context.meta` handling is only needed at MCP tool boundaries (unchanged from feature 004's `_carrier()` pattern).

---

## Review & Acceptance Checklist

- [ ] All 6 user stories have measurable, testable acceptance criteria.
- [ ] All new functional requirements have priority (Must/Should/Could).
- [ ] Non-functional requirements have quantitative targets where applicable.
- [ ] Migration strategy allows reversible, staged rollout.
- [ ] Out-of-scope items are explicitly listed.
- [ ] All 6 open questions have resolutions or explicit "deferred" status.
- [ ] Determinism guarantees (caps, timeouts, retry limits) are code-enforced, not LLM-enforced.
- [ ] Backward compatibility with feature 004 SSE contract is preserved.
- [ ] Spec reviewed against constitution.md principles.
