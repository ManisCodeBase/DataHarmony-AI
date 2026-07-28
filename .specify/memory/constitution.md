# Project Constitution

**Project:** Multi-Agent Report Generation & Data Synchronization Hub  
**Domain:** manibuildsai.com  
**Version:** 1.0.0  
**Created:** 2026-06-21

---

## 1. Project Principles

These are the non-negotiable principles that govern all development decisions throughout every phase of this project.

### 1.1 Architecture Principles

- **1-to-1 MCP Server Mapping**: Each enterprise system (Salesforce, SAP, Workday, Jira, Local) MUST have its own dedicated FastMCP Server. Never combine multiple systems into a single MCP server.
- **Protocol Boundary Respect**: The Hub (MCP Host) NEVER talks directly to enterprise APIs — it ALWAYS goes through the dedicated MCP Server for that system.
- **Schema Isolation**: Each application uses its own PostgreSQL schema (`salesforce`, `sap`, `workday`, `jira`, `hub`, `company`) with strict isolation.
- **Human-in-the-Loop Gate**: All write tool invocations (create, update, delete) MUST be preceded by a human approval gate implemented as a **structural LangGraph node** — never controlled by LLM logic, never bypassable via prompt injection.
- **Deterministic Caps**: All retry limits, step caps, handoff limits, and timeouts MUST be enforced by deterministic Python code in `graph/constants.py`. These values are NEVER delegated to the LLM to decide or override.

### 1.2 Code Quality Standards

- **Type Safety**: All Python code uses type hints. All TypeScript code uses strict mode.
- **Async-First**: All database and network operations MUST use async/await patterns.
- **No Magic Numbers**: Configuration values MUST be environment variables or constants with descriptive names.
- **Meaningful Names**: Functions, variables, and classes MUST have descriptive, self-documenting names.
- **Single Responsibility**: Each module, class, and function should have one clear purpose.

### 1.3 Testing Requirements

- **Unit Tests Required**: Every utility function and business logic module requires unit tests.
- **Integration Tests**: API endpoints require integration tests with a test database.
- **Contract Tests**: MCP tool interfaces require contract tests against known payloads.
- **Coverage Threshold**: Aim for ≥80% line coverage for critical paths.

### 1.4 Observability Standards

- **OpenTelemetry Everywhere**: Every service MUST be instrumented with OpenTelemetry.
- **Trace Propagation**: `traceparent` headers MUST be propagated through all service-to-service calls.
- **Structured Logging**: All logs MUST be structured (JSON) with trace context.
- **Health Endpoints**: Every service MUST expose `GET /api/health` returning `{"status": "ok"}`.

### 1.5 Security Constraints

- **No Hardcoded Secrets**: Secrets MUST come from Azure Key Vault (prod) or `.env` files (dev only).
- **CORS Configuration**: CORS must be explicitly configured per environment — never `allow_origins=["*"]` in production.
- **Input Validation**: All API inputs MUST be validated using Pydantic models.
- **SQL Injection Prevention**: Always use parameterized queries via SQLAlchemy ORM.

### 1.6 Performance Requirements

- **Cold Start Budget**: Container App cold start MUST be ≤5 seconds.
- **API Response Time**: 95th percentile API response time ≤500ms for read operations.
- **MCP Tool Latency**: MCP tool calls should complete within 2 seconds for simple operations.
- **Frontend Load Time**: Initial page load ≤3 seconds on 4G network.

### 1.7 UX Consistency

- **Live Verification**: All spoke UIs MUST show a live polling indicator (green pulsing dot).
- **Polling Interval**: Data grids poll every 3 seconds for real-time verification.
- **Error States**: All UIs MUST display meaningful error messages, never raw stack traces.
- **Loading States**: Every async operation MUST show a loading indicator.

---

## 2. Technology Constraints

### 2.1 Mandated Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Backend Runtime | Python 3.12+ | LangGraph/LangChain ecosystem |
| API Framework | FastAPI | Async support, auto OpenAPI docs |
| MCP Framework | FastMCP | Official MCP Python implementation |
| AI Orchestration | LangGraph 0.6+ | Stateful agent workflows, interrupt/resume, sub-graphs |
| Supervisor Pattern | `langgraph-supervisor` | Canonical 2026 supervisor/worker construction |
| Checkpointing | `langgraph-checkpoint-postgres` | `AsyncPostgresSaver` — persistent multi-turn memory |
| LLM | Azure OpenAI GPT-4o | Enterprise compliance |
| Database | PostgreSQL 16 | JSONB support, enterprise readiness |
| Frontend | React 18 + TypeScript | Type safety, ecosystem |
| Styling | Tailwind CSS 3 | Utility-first, rapid prototyping |
| Build Tool | Vite 5 | Fast HMR, modern bundling |
| Observability | OpenTelemetry → Azure Monitor | Native Azure integration |
| Cloud | Azure Container Apps + Static Web Apps | Scale-to-zero, cost efficiency |
| PDF | xhtml2pdf | Pure Python, no native dependencies, Windows-compatible (WeasyPrint replaced in feature 004 due to GTK3 unavailability on Windows) |

### 2.2 Prohibited Patterns

- ❌ Do NOT use synchronous database drivers (use `asyncpg`, not `psycopg2`)
- ❌ Do NOT use global state for database connections (use dependency injection)
- ❌ Do NOT use `print()` for logging (use structured logging)
- ❌ Do NOT commit `.env` files or secrets to version control
- ❌ Do NOT use `any` type in TypeScript without explicit justification
- ❌ Do NOT combine multiple enterprise systems into a single MCP server

---

## 3. Development Workflow

### 3.1 Branch Strategy

- `main` — production-ready code only
- `feature/{phase}-{component}` — feature development branches
- `fix/{issue-id}` — bug fix branches

### 3.2 Commit Convention

Use Conventional Commits format:
- `feat(phase2/salesforce): add account CRUD endpoints`
- `fix(mcp/sap): handle null inventory quantity`
- `docs(spec): update architecture ADRs`
- `test(hub): add integration tests for chat endpoint`

### 3.3 Pull Request Requirements

- PRs MUST pass all CI checks before merge
- PRs MUST have a clear description linking to the relevant spec
- PRs MUST not increase technical debt without documented justification

---

## 4. Definition of Done

A feature is considered DONE when:

- [ ] All acceptance criteria from the spec are met
- [ ] Unit tests pass with ≥80% coverage for new code
- [ ] Integration tests pass
- [ ] OpenTelemetry traces appear in Application Insights
- [ ] No TypeScript or Python linting errors
- [ ] Code reviewed and approved
- [ ] Documentation updated (if API changes)
- [ ] Health check endpoint returns healthy

---

## 5. Quality Gates

Before moving to the next phase:

1. **Pre-Plan Gate** (`/speckit.clarify`): All ambiguities in requirements resolved
2. **Post-Plan Gate** (`/speckit.analyze`): Technical plan validated against constitution
3. **Pre-Implement Gate** (`/speckit.checklist`): All checklist items verified
4. **Post-Implement Gate**: All acceptance criteria verified with tests

---

*This constitution is referenced by all spec-kit phases and must be followed by all agents and developers working on this project.*
