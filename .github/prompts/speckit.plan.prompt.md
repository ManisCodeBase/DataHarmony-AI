---
description: "Create a technical implementation plan — architecture decisions, tech stack, API design, data models. Run after speckit.specify, before speckit.tasks."
name: "speckit.plan"
argument-hint: "e.g. 'plan feature 007 using FastAPI, PostgreSQL, React' or 'create plan for 006-true-agentic-system'"
agent: "agent"
tools: [read, edit, search]
---

# /speckit.plan

Create a comprehensive technical implementation plan. This is where you specify the **tech stack and architecture**.

## Instructions

1. **Load Prerequisites**:
   - Read [constitution.md](./.specify/memory/constitution.md) for constraints
   - Read `specs/{feature}/spec.md` for requirements

2. **Constitution Compliance Check**:
   - Verify plan aligns with all project principles
   - Document any necessary deviations with justification

3. **Gather Technical Decisions**:
   - Backend: framework, language, runtime
   - Frontend: framework, build tool, styling
   - Database: schema design, migration approach
   - Architecture patterns: agent design, API contracts
   - Security: auth, validation, secrets management
   - Observability: OpenTelemetry spans, structured logging

4. **Create `plan.md`** using the template:
   - Read [plan-template.md](./.specify/templates/plan-template.md)
   - Include Mermaid architecture diagrams
   - Document key decisions with rationale and alternatives
   - Define testing strategy (unit, integration, contract)
   - Identify risks and mitigations

5. **Create Supporting Artifacts** (as needed):
   - `research.md` — Research findings
   - `data-model.md` — Database schema diagrams
   - `contracts/api-spec.json` — OpenAPI contracts

## Output Location
`specs/{feature}/plan.md`

## Templates
- [plan-template.md](./.specify/templates/plan-template.md)
- [constitution.md](./.specify/memory/constitution.md)

## Project Tech Stack (Mandated)
- Backend: Python 3.12+ / FastAPI / asyncpg
- AI Orchestration: LangGraph + LangChain MCP Adapters
- MCP: FastMCP 3.4.2
- Database: PostgreSQL 16 (port 5433, db: mcp_demo)
- Frontend: React 18 + TypeScript + Vite 5 + Tailwind CSS 3
- PDF: xhtml2pdf (NOT WeasyPrint)
- Observability: OpenTelemetry → Azure Monitor
