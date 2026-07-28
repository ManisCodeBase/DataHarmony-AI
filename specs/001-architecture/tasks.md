# Architecture Foundation - Task Breakdown

**Feature ID:** 001-architecture  
**Spec Reference:** [spec.md](./spec.md)  
**Plan Reference:** [plan.md](./plan.md)  
**Status:** [DONE]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## Task Legend

- `[ ]` - Not started
- `[~]` - In progress
- `[x]` - Completed
- `[P]` - Can run in parallel with adjacent `[P]` tasks

---

## User Story 1: System Understanding (US-001-01)

### Checkpoint: Architecture document complete and reviewable

#### T001: Create Master Architecture Document
- **File(s):** `docs/ARCHITECTURE.md`
- **Description:** Create comprehensive architecture document with topology diagrams
- **Acceptance:** Document covers all 15 components with Mermaid diagrams
- [x] Write Executive Summary section
- [x] Create Master System Topology diagram
- [x] Document MCP Host → Client → Server model
- [x] Add Component Inventory table
- [x] Create Azure infrastructure diagrams

#### T002: Document MCP Integration Flow `[P]`
- **File(s):** `docs/ARCHITECTURE.md`
- **Description:** Detail the MCP protocol flow with sequence diagrams
- **Acceptance:** Both Stdio and SSE transport flows documented
- [x] Create Stdio transport sequence diagram
- [x] Create SSE transport sequence diagram
- [x] Document tool discovery process
- [x] Add transport comparison table

#### T003: Document LangGraph Workflow `[P]`
- **File(s):** `docs/ARCHITECTURE.md`
- **Description:** Document tri-agent workflow with state machine diagrams
- **Acceptance:** GraphState schema and workflow documented
- [x] Define GraphState TypedDict schema
- [x] Create workflow flowchart
- [x] Document agent responsibilities
- [x] Add state machine diagram

---

## User Story 2: Design Decision Clarity (US-001-02)

### Checkpoint: All ADRs documented and accepted

#### T004: Write Architecture Decision Records
- **File(s):** `spec/phase1-architecture/SPEC.md`
- **Description:** Document all 7 ADRs with context, rationale, consequences
- **Acceptance:** Each ADR has Decision, Context, Rationale, Consequences, Status
- [x] ADR-001: 1-to-1 MCP Server Per Application
- [x] ADR-002: Azure Container Apps over Functions
- [x] ADR-003: Schema-Per-Spoke on Shared PostgreSQL
- [x] ADR-004: OpenTelemetry → Azure App Insights
- [x] ADR-005: FastMCP for MCP Server Implementation
- [x] ADR-006: Polling for Spoke Live Verification Grid
- [x] ADR-007: WeasyPrint for PDF Generation

---

## User Story 3: Repository Navigation (US-001-03)

### Checkpoint: Repository structure documented and created

#### T005: Define Repository Structure
- **File(s):** `spec/phase1-architecture/SPEC.md`, `spec/README.md`
- **Description:** Document complete monorepo directory structure
- **Acceptance:** All directories documented with owner phase
- [x] Document apps/ structure
- [x] Document mcp_servers/ structure
- [x] Document shared/ structure
- [x] Document infra/ structure
- [x] Document spec/ structure

#### T006: Define Naming Conventions `[P]`
- **File(s):** `spec/README.md`
- **Description:** Establish naming conventions for all artifact types
- **Acceptance:** Conventions documented in README
- [x] Python file naming
- [x] React component naming
- [x] API route naming
- [x] MCP tool naming
- [x] Database table naming
- [x] Docker image naming
- [x] Azure resource naming

#### T007: Create Shared OTel Module `[P]`
- **File(s):** `shared/otel/setup.py`, `shared/otel/headers.py`
- **Description:** Create shared telemetry configuration module
- **Acceptance:** Module can be imported by all services
- [x] Create init_telemetry() function
- [x] Create get_trace_headers() function
- [x] Add module __init__.py

#### T008: Document Local Development Sequence
- **File(s):** `spec/phase1-architecture/SPEC.md`
- **Description:** Document step-by-step local development startup
- **Acceptance:** Developer can start all services following the sequence
- [x] PostgreSQL startup
- [x] Database migrations
- [x] Seed data scripts
- [x] Backend startup sequence
- [x] MCP server startup
- [x] Frontend startup

---

## Final Integration & Validation

#### T-FINAL-01: Architecture Review
- **Description:** Review all architecture documents for completeness
- **Acceptance:** All diagrams render correctly, no broken links
- [x] Verify all Mermaid diagrams render
- [x] Check all internal links work
- [x] Validate component counts match (15 total)

#### T-FINAL-02: Spec-Kit Structure Update
- **Description:** Update README to reference spec-kit structure
- **Acceptance:** Phase map and quick reference updated
- [x] Update phase map table
- [x] Update repository quick reference
- [x] Add getting started section

---

## Task Summary

| Status | Count |
|--------|-------|
| Total Tasks | 10 |
| Completed | 10 |
| In Progress | 0 |
| Not Started | 0 |

---

## Execution Wave DAG

```mermaid
flowchart LR
    subgraph Wave1 [Wave 1 - Foundation]
        T001[Architecture Doc]
    end
    subgraph Wave2 [Wave 2 - Parallel Details]
        T002[MCP Flow]
        T003[LangGraph]
        T006[Naming]
        T007[OTel Module]
    end
    subgraph Wave3 [Wave 3 - Standards]
        T004[ADRs]
        T005[Repo Structure]
        T008[Dev Sequence]
    end
    subgraph Wave4 [Wave 4 - Finalize]
        TF1[Review]
        TF2[Update README]
    end
    
    T001 --> T002
    T001 --> T003
    T001 --> T006
    T001 --> T007
    T002 --> T004
    T003 --> T004
    T004 --> T005
    T005 --> T008
    T006 --> TF1
    T007 --> TF1
    T008 --> TF2
    TF1 --> TF2
```

---

## Notes

- This phase produces documentation only — no implementation code
- All documents created here are referenced by subsequent phases
- ADRs are final once accepted; changes require new ADRs
