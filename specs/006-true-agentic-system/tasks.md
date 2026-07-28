# True Agentic System - Task Breakdown

**Feature ID:** 006-true-agentic-system
**Spec Reference:** [spec.md](./spec.md)
**Plan Reference:** [plan.md](./plan.md)
**Data-Model:** [data-model.md](./data-model.md)
**Status:** [TASKS]
**Created:** 2026-07-12
**Updated:** 2026-07-12

---

## Task Legend

- `[ ]` — Not started
- `[~]` — In progress
- `[x]` — Completed
- `[P]` — Can run in parallel with adjacent `[P]` tasks
- `(depends on T###)` — Explicit dependency

Tasks are grouped by **spec.md user story** so each story is independently verifiable.

---

## Phase 0: Setup & Scaffolding

### Checkpoint: `HUB_MODE=legacy` still runs feature 004 unchanged; new modules importable.

#### T001: Add 2026 LangGraph packages
- **File(s):** `apps/hub-backend/requirements.txt`
- **Description:** Add version-pinned entries per [plan.md § 3.1](./plan.md#31-backend-additions-to-feature-004).
- **Acceptance:** `pip install -r requirements.txt` succeeds in a fresh venv.
- [x] Add `langgraph>=0.6,<0.7`
- [x] Add `langgraph-checkpoint-postgres>=2.0,<3`
- [x] Add `langgraph-supervisor>=0.1,<0.2`
- [x] Add `langchain-openai>=0.3`
- [x] Verify `langchain-mcp-adapters>=0.2`
- [x] Add `psycopg[binary]>=3.1,<4` (direct driver required by `langgraph-checkpoint-postgres` — distinct from `asyncpg` used by the app)
- [x] Add `psycopg-pool>=3.1,<4` (connection pool for `AsyncPostgresSaver`)
- [x] Add `react-diff-viewer-continued` to `apps/hub-frontend/package.json` (for ApprovalCard diff view)
- [x] Add `@monaco-editor/react` to `apps/hub-frontend/package.json` (for Modify JSON editor)

#### T002: `HUB_MODE` env flag & settings
- **File(s):** `apps/hub-backend/settings.py`
- **Description:** Add `HUB_MODE` env-driven enum for staged rollout.
- **Acceptance:** `settings.hub_mode` resolves to one of the 6 valid values.
- [x] Add `HubMode` `Literal` type
- [x] Add `hub_mode` field in `Settings`, default `"legacy"`
- [x] Add validator rejecting unknown values

#### T003: Directory & module scaffolding `[P]` `(depends on T001)`
- **File(s):** new dirs under `apps/hub-backend/`
- **Description:** Create empty modules so imports work throughout phases.
- **Acceptance:** All `import` lines in `plan.md § 6` resolve without runtime error.
- [x] Create `apps/hub-backend/agents/workers/`
- [x] Create `apps/hub-backend/agents/plan_models.py` (empty)
- [x] Create `apps/hub-backend/agents/plan_execute.py` (empty)
- [x] Create `apps/hub-backend/agents/synthesis.py` (empty)
- [x] Create `apps/hub-backend/agents/synthesis_models.py` (empty)
- [x] Create `apps/hub-backend/graph/approval_gate.py` (empty)
- [x] Create `apps/hub-backend/graph/approval_models.py` (empty)
- [x] Create `apps/hub-backend/graph/handoff_models.py` (empty)
- [x] Create `apps/hub-backend/graph/tool_registry.py` (empty — populated in T110)
- [x] Create `apps/hub-backend/graph/diff_preview.py` (empty)
- [x] Create `apps/hub-backend/graph/constants.py` with caps from [data-model.md § 8](./data-model.md#8-constants--caps-deterministic)
- [x] Create `apps/hub-backend/graph/supervisor.py` (empty)
- [x] Create `apps/hub-backend/graph/supervisor_fallback.py` (empty, guarded)
- [x] Create `apps/hub-backend/agents/planner.md` (empty — planner system prompt, populated in T303)
- [x] Create `apps/hub-backend/agents/observer.md` (empty — observer system prompt, populated in T305)
- [x] Create `apps/hub-backend/agents/supervisor.md` (empty — supervisor system prompt, populated in T504)
- [x] Create `apps/hub-backend/agents/template_resolver.py` (empty — populated in T302)

#### T004: Contract skeletons `[P]` `(depends on T001)`
- **File(s):** `specs/006-true-agentic-system/contracts/`
- **Description:** JSON Schema files for new API and SSE payloads.
- **Acceptance:** `jsonschema` validates all schemas.
- [x] Create `contracts/api-spec.json` (OpenAPI 3.1 stub with new endpoints)
- [x] Create `contracts/sse-events.json` (event → payload schema map)

---

## User Story 1: US-006-01 Persistent Multi-Turn Conversations

### Checkpoint: Turn 2 references turn 1 result; browser reload restores history.

#### T101: Wire `AsyncPostgresSaver` `(depends on T001,T002)`
- **File(s):** `apps/hub-backend/main.py`, `apps/hub-backend/graph/graph_builder.py`
- **Description:** Add lifespan-scoped pool + checkpointer; pass into every `.compile()`.
- **Acceptance:** `hub.langgraph_checkpoints` table auto-created on first startup.
- [x] Add `AsyncConnectionPool` (using `psycopg-pool`) in FastAPI `lifespan`
- [x] Call `AsyncPostgresSaver.setup()` at startup
- [x] Store checkpointer on `app.state.checkpointer`
- [x] Pass into `graph.compile(checkpointer=...)` for main graph
- [x] Extend `GET /api/health` response to include `"checkpointer": {"connected": true|false}` — verify by pinging the pool; return `"degraded"` if checkpointer is unreachable (constitution §1.4 health endpoint requirement)

#### T102: Extend `POST /api/chat` with `thread_id` `[P]` `(depends on T101)`
- **File(s):** `apps/hub-backend/routers/chat.py`, `apps/hub-backend/schemas.py`
- **Description:** Accept optional `thread_id`; generate if absent; return in response.
- **Acceptance:** Test round-trips thread_id.
- [x] Update `ChatRequest`, `ChatResponse` Pydantic models
- [x] Generate UUID v4 if not provided
- [x] Pass `{"configurable": {"thread_id": thread_id}}` into graph invocation

#### T103: Add `hub.conversations` and `hub.pending_approvals` tables `[P]` `(depends on T101)`
- **File(s):** `apps/hub-backend/models.py`, Alembic migration
- **Description:** Denormalized thread index per [data-model.md § 1.2](./data-model.md#12-conversation-index) and a queryable side-table for approval sweeper per [data-model.md § 1.4](./data-model.md#14-pending-approvals-side-table).
- **Acceptance:** Both tables exist; conversations upserts on each turn; pending_approvals rows are inserted on interrupt and deleted on resume.
- [x] Create SQLAlchemy `Conversation` model (includes `pending_approval_expires_at` nullable column)
- [x] Create SQLAlchemy `PendingApproval` model with `(thread_id, checkpoint_id, expires_at, tool_name, system)` columns
- [x] Write Alembic migration `006_add_conversations_and_pending_approvals.py`
- [ ] Add post-turn upsert hook for `conversations`
- [ ] Add insert hook (in approval_gate) when interrupt fires
- [ ] Add delete hook (in resume endpoint) when approval is resolved

#### T104: New conversation endpoints `(depends on T102,T103)`
- **File(s):** `apps/hub-backend/routers/conversations.py`
- **Description:** `GET /api/conversations`, `GET /api/conversations/{id}`, `DELETE /api/conversations/{id}`.
- **Acceptance:** All three endpoints pass integration tests.
- [x] Implement listing endpoint
- [x] Implement detail endpoint
- [x] Implement delete endpoint (cascades to checkpoints)

#### T105: Summarization node for long threads `[P]` `(depends on T102)`
- **File(s):** `apps/hub-backend/graph/summarizer.py`
- **Description:** After 20 turns, collapse older messages via LLM summary.
- **Acceptance:** Turn 21+ conversations still fit in context.
- [x] Detect turn_count threshold
- [x] Insert summary as system message
- [x] Trim messages preserving last 5 + summary

#### T106: Frontend — thread_id in localStorage + ConversationList `(depends on T104)`
- **File(s):** `apps/hub-frontend/src/hooks/useThread.ts`, `apps/hub-frontend/src/components/ConversationList.tsx`
- **Description:** Persist thread_id, allow switching, "New Conversation" button.
- **Acceptance:** Reload restores conversation.
- [x] Create `useThread` hook
- [x] Post thread_id with each chat message
- [x] Render conversation list from `GET /api/conversations`
- [x] Handle new/delete/switch actions

#### T108: Tests for US-006-01 `[P]` `(depends on T101–T110)`
- **File(s):** `apps/hub-backend/tests/integration/test_multi_turn_memory.py`
- **Description:** Full round-trip test.
- **Acceptance:** All tests pass with real PostgreSQL.
- [ ] Test thread creation
- [ ] Test turn 2 references turn 1
- [ ] Test browser reload restores
- [ ] Test conversation deletion cascades

#### T109: Extend `cleanup_router.py` for checkpoint retention `[P]` `(depends on T101,T103)`
- **File(s):** `apps/hub-backend/routers/cleanup_router.py`
- **Description:** The existing cleanup endpoint only purges `hub.report_archive`. Extend it to also purge `hub.langgraph_checkpoints`, `hub.langgraph_checkpoint_writes`, and `hub.langgraph_checkpoint_blobs` rows older than 30 days, plus cascade-delete orphaned `hub.conversations` and `hub.pending_approvals` rows.
- **Acceptance:** After cleanup, rows older than 30 days are removed; `hub.report_archive` purge is unaffected.
- [x] Add `DELETE FROM hub.langgraph_checkpoints WHERE created_at < NOW() - INTERVAL '30 days'`
- [x] Add corresponding deletes for `checkpoint_writes` and `checkpoint_blobs` (same age filter via JOIN to checkpoint `thread_id`)
- [x] Delete `hub.conversations` rows with `last_activity < NOW() - INTERVAL '30 days'`
- [x] Delete `hub.pending_approvals` rows with `expires_at < NOW() - INTERVAL '1 day'` (safety flush beyond timeout window)
- [ ] Unit test: `test_checkpoint_cleanup.py` — assert rows older than 30 days are purged; rows within 30 days survive

#### T110: Write tool registry ground-truth `[P]` `(depends on T003)`
- **File(s):** `apps/hub-backend/graph/tool_registry.py`
- **Description:** FR-205 states read/write classification is "determined by tool-registry metadata." Create an authoritative dict mapping each of the 32 tool names to its operation (`"read"` | `"write"` | `"ping"`), sourced from ARCHITECTURE.md §3. The `write_approval_gate` cross-checks `PlanStep.operation` against this registry, overriding any LLM misclassification to prevent approval bypasses.
- **Acceptance:** All 32 tools present; gate test with a LLM-misclassified write tool still triggers interrupt.
- [x] Implement `TOOL_OPERATION_REGISTRY: dict[str, Literal["read","write","ping"]]` mapping all 32 tools (13 write, 14 read, 5 ping)
- [x] Add `get_operation(tool_name: str) -> Literal["read","write","ping"]` helper that raises `ValueError` on unknown tool name
- [ ] Update `write_approval_gate` to call `get_operation(step.tool_name)` instead of trusting `step.operation` from the LLM planner
- [x] Unit test: `test_tool_registry.py` — all 32 tools present; write tools all return `"write"`; `ValueError` on unknown tool

---

## User Story 2: US-006-02 Human-in-the-Loop Write Approval

### Checkpoint: Every write is gated; reads flow through untouched.

#### T201: Approval models `(depends on T003)`
- **File(s):** `apps/hub-backend/graph/approval_models.py`
- **Description:** `ApprovalRequest`, `ApprovalDecision` per [data-model.md § 2.2](./data-model.md#22-approval-models).
- **Acceptance:** Pydantic validation tests pass.
- [x] Implement `ApprovalRequest`
- [x] Implement `ApprovalDecision`

#### T202: `write_approval_gate` node `(depends on T201)`
- **File(s):** `apps/hub-backend/graph/approval_gate.py`
- **Description:** Interrupts on write, passes reads through, generates human_summary via small LLM call.
- **Acceptance:** Read tools bypass; write tools halt with correct payload.
- [x] Detect operation via tool registry
- [x] Call `interrupt(...)` for writes
- [x] Pass through reads
- [x] Handle approve/reject/modify decision

#### T203: Resume endpoint `(depends on T202)`
- **File(s):** `apps/hub-backend/routers/chat.py`
- **Description:** `POST /api/chat/{thread_id}/resume` uses `Command(resume=...)`.
- **Acceptance:** Approve continues; reject stops; modify substitutes args; concurrent resume returns 409.
- [ ] Validate `ResumeRequest` (Pydantic — `decision`, optional `args`, optional `reason`)
- [x] Load latest checkpoint from `AsyncPostgresSaver` using `thread_id`
- [x] **Concurrent approval guard:** compare `checkpoint_id` from request body against the stored `checkpoint_id`; if mismatch return `HTTP 409 Conflict` with `{"error": "checkpoint_stale", "message": "This approval was already decided. Reload to see the current state."}` — prevents two browser tabs from double-approving the same write
- [x] Invoke `graph.ainvoke(Command(resume=decision_payload), config=configurable(thread_id))`
- [x] On successful resume, delete the corresponding row from `hub.pending_approvals` (T103)
- [x] Return `ResumeResponse` with `{"status": "resumed", "decision": decision}`

#### T204: SSE `approval_required` event `[P]` `(depends on T202)`
- **File(s):** `apps/hub-backend/routers/events.py`
- **Description:** Emit event when graph raises interrupt.
- **Acceptance:** Frontend receives event with all required fields.
- [x] Detect interrupt state in stream
- [x] Serialize `ApprovalRequest` to JSON
- [x] Include `checkpoint_id` for optimistic concurrency

#### T205: Diff preview builder `[P]` `(depends on T201)`
- **File(s):** `apps/hub-backend/graph/diff_preview.py`
- **Description:** For updates, fetch current entity via read tool; build `{before, after}`.
- **Acceptance:** Update on `salesforce.accounts` shows correct before/after.
- [x] Map write tool → paired read tool
- [x] Handle "no before" case for creates

#### T206: Approval timeout sweeper `[P]` `(depends on T202,T103)`
- **File(s):** `apps/hub-backend/routers/cleanup_router.py`, `apps/hub-backend/main.py`
- **Acceptance:** Approval that goes unanswered for 15 minutes is auto-rejected.
- [x] Register `asyncio` background task in FastAPI `lifespan` — runs every 60 seconds
- [x] Query: `SELECT thread_id, checkpoint_id FROM hub.pending_approvals WHERE expires_at < NOW()`
- [x] For each stale row: call `graph.ainvoke(Command(resume={"decision": "timeout", "reason": "Approval timeout after 15 minutes"}), config=configurable(thread_id))`
- [x] Delete the row from `hub.pending_approvals` after auto-reject
- [x] Emit SSE `agent_message` event: "Approval for {tool_name} timed out and was automatically rejected"
- [ ] Integration test: `test_approval_timeout.py` — mock `expires_at` to be in the past; verify graph completes with rejection

#### T207: Frontend — ApprovalCard `(depends on T203,T204)`
- **File(s):** `apps/hub-frontend/src/components/ApprovalCard.tsx`
- **Acceptance:** All three actions round-trip; error states rendered; 409 stale state handled gracefully.
- [x] Card renders on `approval_required` SSE event within 200ms (NFR-110)
- [x] Show human-readable summary (from `human_summary` field)
- [x] Approve / Reject buttons with loading state while request is in flight
- [x] Modify mode: opens `@monaco-editor/react` JSON editor pre-filled with `tool_args`; validates JSON before submit
- [x] Diff view: render `diff_preview.before` / `diff_preview.after` via `react-diff-viewer-continued`; for creates (no `before`), show "New record" label only with proposed values
- [x] Posts to `POST /api/chat/{thread_id}/resume` with `{decision, args?, checkpoint_id}`
- [x] **`checkpoint_stale` (409) handling:** if resume returns 409, show inline error banner — auto-dismisses after 5 seconds; disables all action buttons
- [x] Show `expires_at` countdown timer — turn card orange at <2 min remaining; show "Expired" when past
- [x] Accessibility: all buttons keyboard-focusable

#### T208: Tests for US-006-02 `[P]` `(depends on T201–T207)`
- **File(s):** `apps/hub-backend/tests/integration/`
- **Description:** Cover approve, reject, modify, timeout, restart-mid-approval.
- **Acceptance:** All 5 flows pass.
- [x] `test_write_approval_flow.py` (approve + reject + modify flows)
- [ ] `test_approval_timeout.py`
- [ ] `test_approval_survives_restart.py`

---

## User Story 3: US-006-03 Plan-and-Execute

### Checkpoint: 3-step chained plan with dependent tool args executes correctly.

#### T301: `Plan` / `PlanStep` / `PlanStepResult` models `(depends on T003)`
- **File(s):** `apps/hub-backend/agents/plan_models.py`
- **Description:** Full Pydantic definitions per [data-model.md § 2.1](./data-model.md#21-plan-models).
- **Acceptance:** DAG validator rejects cycles + forward refs.
- [x] Implement `PlanStep`
- [x] Implement `Plan` with `model_validator`
- [x] Implement `PlanStepResult`

#### T302: Template resolver `[P]` `(depends on T301)`
- **File(s):** `apps/hub-backend/agents/template_resolver.py`
- **Description:** Pure-Python `{{$stepN.field.path[0].id}}` substitutor.
- **Acceptance:** ≥ 95% unit test coverage on resolver.
- [x] Parse template syntax
- [x] Resolve against `PlanStepResult` list
- [x] Raise on missing / typed mismatch

#### T303: `planner_node` `(depends on T301)`
- **File(s):** `apps/hub-backend/agents/plan_execute.py`
- **Description:** `llm.with_structured_output(Plan)`; caps replans at 2.
- **Acceptance:** Bad plans trigger replan up to cap.
- [x] Build planner prompt (agents/planner.md)
- [x] Invoke structured output
- [x] Validate + optionally replan

#### T304: `executor_node` `[P]` `(depends on T302)`
- **File(s):** `apps/hub-backend/agents/plan_execute.py`
- **Description:** Executes one step; substitutes args from prior results.
- **Acceptance:** 60s per-step timeout; failures captured in `PlanStepResult`.
- [x] Resolve args
- [x] Invoke tool via MCP pool
- [x] Wrap in `asyncio.wait_for(60)`

#### T305: `observer_node` `[P]` `(depends on T301)`
- **File(s):** `apps/hub-backend/agents/plan_execute.py`
- **Description:** `llm.with_structured_output(ObserverDecision)`; decides next_step/replan/done.
- **Acceptance:** All 3 decisions reachable.
- [x] Define `ObserverDecision` Pydantic model
- [x] Build observer prompt (agents/observer.md)
- [x] Return `Command(goto=...)`

#### T306: SSE `plan_*` events `[P]` `(depends on T303–T305)`
- **File(s):** `apps/hub-backend/routers/events.py`
- **Description:** Emit `plan_created`, `plan_step_start`, `plan_step_end`, `plan_replanned`, `plan_complete`.
- **Acceptance:** Frontend receives all 5 event types.
- [x] Hook events at node boundaries (via `pending_sse_events` state field)
- [x] Serialize per contracts/sse-events.json

#### T307: Replace `data_gathering` in main graph `(depends on T303–T306)`
- **File(s):** `apps/hub-backend/graph/graph_builder.py`
- **Description:** When `HUB_MODE >= v6_planexec`, replace `data_gathering` node with plan-execute subgraph.
- **Acceptance:** `HUB_MODE=v6_planexec` E2E test passes.
- [x] Add `_build_planexec_subgraph()`
- [x] Register in main graph conditional on `HUB_MODE`

#### T308: Frontend — PlanTimeline `[P]` `(depends on T306)`
- **File(s):** `apps/hub-frontend/src/components/PlanTimeline.tsx`
- **Description:** Renders live plan progress with step status pills.
- **Acceptance:** Timeline advances in real time.
- [x] Subscribe to `plan_*` events
- [x] Render step cards
- [x] Animate status transitions

#### T309: Tests for US-006-03 `[P]` `(depends on T301–T308)`
- **File(s):** `apps/hub-backend/tests/`
- **Description:** Unit + integration coverage for all plan-execute paths including failure recovery.
- **Acceptance:** All tests pass; failure paths each explicitly covered.
- [x] Unit: `test_plan_validator.py` (cycles, forward-refs, step count cap, empty plan rejection)
- [x] Unit: `test_template_resolver.py` (paths, array indexes, nested fields, missing-field raises ValueError, type preservation)
- [x] Unit: `test_plan_step_failure.py` — explicitly test all three failure recovery paths
- [x] Integration: `test_plan_execute_chain.py` — 3-step chained plan

---

## User Story 4: US-006-04 Cross-System Synthesis

### Checkpoint: Multi-system query produces "Cross-System Insights" section in PDF.

#### T401: Synthesis models `(depends on T003)`
- **File(s):** `apps/hub-backend/agents/synthesis_models.py`
- **Description:** All 5 models per [data-model.md § 2.3](./data-model.md#23-synthesis-models).
- **Acceptance:** Empty findings recognized as such.
- [x] `Correlation`, `Anomaly`, `RiskFlag`, `Recommendation`
- [x] `SynthesisFindings` with `is_empty` property

#### T402: `synthesis_node` `(depends on T401)`
- **File(s):** `apps/hub-backend/agents/synthesis.py`
- **Description:** Group outputs deterministically; skip if <2 systems; structured output; 30s timeout.
- **Acceptance:** Skip logic verified; timeout returns empty.
- [x] Group by system in Python
- [x] Early return when `len(grouped) < 2`
- [x] `asyncio.wait_for(structured.ainvoke(...), 30)`
- [x] Emit `synthesis_findings` SSE event

#### T403: Markdown template extension `[P]` `(depends on T401)`
- **File(s):** `apps/hub-backend/report/markdown_builder.py`, `report/templates/*.md`
- **Description:** Render "Cross-System Insights" section when findings non-empty.
- **Acceptance:** PDF includes section only when findings present.
- [x] Add `synthesis_section.md` Jinja partial
- [x] Wire into all 3 intent templates (read/write/mixed)

#### T404: Main-graph wiring `(depends on T402,T403)`
- **File(s):** `apps/hub-backend/graph/graph_builder.py`
- **Description:** Add `synthesis_node` between plan-execute and `report_compiler` when `HUB_MODE>=v6_synthesis`.
- **Acceptance:** `HUB_MODE=v6_synthesis` E2E passes.
- [x] Add node + edges
- [x] Route conditional on system_count

#### T405: Tests for US-006-04 `[P]` `(depends on T401–T404)`
- **File(s):** `apps/hub-backend/tests/`
- **Description:** Unit + E2E.
- **Acceptance:** All tests pass.
- [x] Unit: `test_synthesis_grouping.py`
- [x] Unit: `test_synthesis_skip.py` (single-system input)
- [ ] Integration: `test_synthesis_findings_rendered.py`

---

## User Story 5: US-006-05 Supervisor / Workers

### Checkpoint: Supervisor dispatches sub-questions to workers; handoff tree visible in UI.

#### T501: Worker prompts `[P]` `(depends on T003)`
- **File(s):** `apps/hub-backend/agents/workers/*.md`
- **Description:** Domain-specific system prompts for each of 5 workers.
- **Acceptance:** Prompts reviewed and version-controlled.
- [x] `salesforce.md`
- [x] `sap.md`
- [x] `workday.md`
- [x] `jira.md`
- [x] `local.md`

#### T502: Worker subgraph builders `(depends on T307,T501)`
- **File(s):** `apps/hub-backend/agents/workers/*_worker.py`
- **Description:** One `build_*_worker(llm, tools)` per system, wrapping the plan-execute loop with scoped tools.
- **Acceptance:** Each compiles independently and can be invoked in isolation.
- [x] `salesforce_worker.py`
- [x] `sap_worker.py`
- [x] `workday_worker.py`
- [x] `jira_worker.py`
- [x] `local_worker.py`

#### T503: `HandoffRecord` + state extension `[P]` `(depends on T003)`
- **File(s):** `apps/hub-backend/graph/handoff_models.py`, `apps/hub-backend/graph/state.py`
- **Description:** Track handoff history with cap.
- **Acceptance:** `MAX_HANDOFFS_PER_TURN` enforced by hook.
- [x] Implement `HandoffRecord`
- [x] Extend `GraphState`
- [x] Add cap-enforcement hook

#### T504: Supervisor construction `(depends on T502,T503)`
- **File(s):** `apps/hub-backend/graph/supervisor.py`
- **Description:** Use `create_supervisor` per [research.md § 4](./research.md#4-supervisor-pattern-langgraph-supervisor).
- **Acceptance:** Supervisor compiles; handoff events emitted.
- [x] Import `langgraph_supervisor.create_supervisor`
- [x] Assemble workers
- [x] Compile with checkpointer + name

#### T505: Main graph switch `(depends on T504)`
- **File(s):** `apps/hub-backend/graph/graph_builder.py`
- **Description:** When `HUB_MODE=v6`, wire supervisor in place of standalone plan-execute.
- **Acceptance:** `HUB_MODE=v6` E2E passes.
- [x] Conditional wiring
- [x] Handoff cap hook registered

#### T506: SSE `handoff_*` events `[P]` `(depends on T504)`
- **File(s):** `apps/hub-backend/routers/events.py`
- **Description:** Emit `handoff_start` / `handoff_end`.
- **Acceptance:** Frontend receives both.
- [x] Detect from supervisor stream (via `pending_sse_events` in fallback; ToolMessage stream in canonical)
- [x] Serialize per contract

#### T507: NodeTracker handoff tree `[P]` `(depends on T506)`
- **File(s):** `apps/hub-frontend/src/components/NodeTracker.tsx`
- **Description:** Extend existing component to render supervisor→worker tree.
- **Acceptance:** Nested nodes visible; existing behavior unchanged.
- [x] Add tree rendering
- [x] Handle cap-reached state

#### T508: Fallback supervisor `[P]` `(depends on T503)`
- **File(s):** `apps/hub-backend/graph/supervisor_fallback.py`
- **Description:** Hand-rolled router per [research.md § 8](./research.md#8-fallback-option-hand-rolled-supervisor). Guarded behind env `HUB_SUPERVISOR=fallback`.
- **Acceptance:** Passes same integration tests as canonical supervisor.
- [x] Implement router node with `Send` / `Command`
- [x] Same event contract
- [x] Documented in code comments

#### T509: Tests for US-006-05 `[P]` `(depends on T501–T508)`
- **File(s):** `apps/hub-backend/tests/`
- **Description:** Unit + integration.
- **Acceptance:** All tests pass on canonical AND fallback supervisor.
- [x] Unit: `test_handoff_cap.py`
- [ ] Integration: `test_supervisor_handoff.py`
- [ ] Integration: `test_supervisor_fallback.py`
- [ ] Integration: `test_worker_unavailability.py`

---

## User Story 6: US-006-06 Backward-Compatible Frontend & SSE Contract

### Checkpoint: With `HUB_MODE=legacy`, feature 004 UI is 100% unchanged.

#### T601: SSE contract regression test `(depends on T204,T306,T506)`
- **File(s):** `apps/hub-backend/tests/contract/test_sse_backward_compat.py`
- **Description:** Verify all feature 004 events still emit with unchanged schemas.
- **Acceptance:** Every legacy event produced in v6 mode too.
- [x] Snapshot legacy events (schema definitions)
- [x] Diff against v6 output (no event-type collisions verified)

#### T602: OpenAPI drift check `[P]` `(depends on T104,T203)`
- **File(s):** `contracts/api-spec.json`, `apps/hub-backend/tests/contract/test_openapi_drift.py`
- **Description:** Fail CI if new endpoints break old ones.
- **Acceptance:** All 004 endpoints unchanged in signature.
- [x] Extract OpenAPI from FastAPI (router introspection)
- [x] Compare against 004 golden file (`api_004_golden.json`)

#### T603: Feature-flag matrix E2E `(depends on all above)`
- **File(s):** `apps/hub-backend/tests/e2e/test_hub_mode_matrix.py`
- **Description:** Run same query under all 6 `HUB_MODE` values; verify outputs progress correctly.
- **Acceptance:** Legacy identical to 004; each stage strictly adds capability.
- [x] Parametrize over `HUB_MODE`
- [x] Assert per-stage feature availability

---

## Final Integration & Validation

#### T-FINAL-01: OTel end-to-end trace test `(depends on all)`
- **File(s):** `apps/hub-backend/tests/e2e/test_trace_parenthood.py`
- **Description:** Verify browser → API → supervisor → worker → MCP → backend span parenthood.
- **Acceptance:** Single trace tree in Jaeger/console exporter.
- [ ] Enable console exporter
- [ ] Run cross-system query
- [ ] Assert span parenthood

#### T-FINAL-02: Load / performance sanity
- **File(s):** `apps/hub-backend/tests/perf/`
- **Description:** Verify NFR-101 (20s p95 turn latency) and NFR-102 (100ms p95 checkpoint write).
- **Acceptance:** Both budgets met.
- [ ] p95 latency script
- [ ] Checkpoint benchmark

#### T-FINAL-03: Documentation refresh
- **File(s):** `docs/ARCHITECTURE.md`, `AGENTS.md`, `apps/hub-backend/README.md`, `README.md`
- **Description:** Update all docs; mark feature 006 status DONE in `specs/README.md`.
- **Acceptance:** Diagrams reflect supervisor/worker + HITL.
- [ ] Update system diagram
- [ ] Update port map (unchanged)
- [ ] Add new SSE events to docs
- [ ] Add `HUB_MODE` runbook section

#### T-FINAL-04: Remove `analysis` node (post-bake)
- **File(s):** `apps/hub-backend/agents/analysis.py`, `apps/hub-backend/graph/graph_builder.py`
- **Description:** After v6 has been stable for 30 days in prod, remove vestigial `analysis` node.
- **Acceptance:** Graph builds without `analysis`.
- [ ] Delete `agents/analysis.py`
- [ ] Remove edges
- [ ] Update tests

#### T-FINAL-05: Constitution + spec catalog update
- **File(s):** `specs/README.md`, `.specify/memory/constitution.md`
- **Description:** Mark 006 as DONE. Add constitutional principles for HITL and determinism caps. Fix stale references.
- **Acceptance:** Catalog and constitution reference 006; no stale references remain.
- [ ] Update catalog table — mark 006 as DONE
- [ ] Add HITL principle: "All write tool invocations MUST be preceded by a human approval gate implemented as a structural LangGraph node — never bypassed by LLM"
- [ ] Add "all caps deterministic" principle: "All retry limits, step caps, handoff caps, and timeouts MUST be enforced by deterministic Python code in `graph/constants.py` — never delegated to the LLM"
- [ ] **Fix stale WeasyPrint reference (Gap 8):** In §2.1 Mandated Stack, replace `WeasyPrint` with `xhtml2pdf` as the mandated PDF library (WeasyPrint was replaced in feature 004 due to Windows GTK3 incompatibility)
- [ ] Add `AsyncPostgresSaver` (`langgraph-checkpoint-postgres`) to §2.1 Mandated Stack
- [ ] Add `langgraph-supervisor` to §2.1 Mandated Stack

---

## Task Summary

| Category | Count |
|---|---|
| Phase 0 setup | 4 |
| US-006-01 memory | 9 (T101–T110, includes T109 checkpoint cleanup + T110 tool registry) |
| US-006-02 HITL | 8 |
| US-006-03 plan-execute | 9 |
| US-006-04 synthesis | 5 |
| US-006-05 supervisor | 9 |
| US-006-06 back-compat | 3 |
| Final integration | 5 |
| **Total** | **52** |

---

## Execution Wave DAG

```mermaid
flowchart LR
    subgraph W0 [Wave 0 — Setup]
        T001[T001 deps] --> T002[T002 HUB_MODE]
        T002 --> T003[T003 scaffolding]
        T002 --> T004[T004 contracts]
    end

    subgraph W1 [Wave 1 — Memory]
        T101 --> T102 & T103 --> T104 --> T106
        T102 --> T105
        T101 --> T107
    end

    subgraph W2 [Wave 2 — HITL]
        T201 --> T202 --> T203 & T204 & T205 & T206 --> T207 --> T208
    end

    subgraph W3 [Wave 3 — Plan-Execute]
        T301 --> T302 & T303 & T305
        T302 --> T304
        T303 & T304 & T305 --> T306 & T307 --> T308 --> T309
    end

    subgraph W4 [Wave 4 — Synthesis]
        T401 --> T402 & T403 --> T404 --> T405
    end

    subgraph W5 [Wave 5 — Supervisor]
        T501 --> T502
        T502 & T503 --> T504 --> T505 & T506 & T508 --> T507 --> T509
    end

    subgraph W6 [Wave 6 — Compat]
        T601 & T602 --> T603
    end

    subgraph WF [Final]
        TF01[T-FINAL-01]
        TF02[T-FINAL-02]
        TF03[T-FINAL-03]
        TF04[T-FINAL-04]
        TF05[T-FINAL-05]
    end

    W0 --> W1 --> W2 --> W3 --> W4 --> W5 --> W6 --> WF
```

---

## Notes

- Tasks marked `[P]` inside the same wave can be executed in parallel.
- Each user story checkpoint validates that the story works independently before proceeding.
- Every wave corresponds to one migration stage (`HUB_MODE=v6_memory`, `v6_hitl`, ...) so partial rollouts are always shippable.
- Never modify tools in `mcp_servers/*` — they remain the exclusive enterprise interface (constitution § 1.1).
- Determinism: all caps in `graph/constants.py` are enforced in Python, never delegated to the LLM (NFR-105).
