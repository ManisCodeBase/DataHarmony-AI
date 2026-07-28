# Agent Instructions

This document provides instructions for AI coding agents working on this project.

## Project Overview

This is a **Multi-Agent Report Generation & Data Synchronization Hub** that demonstrates MCP-driven multi-agent CRUD orchestration across enterprise systems.

## Spec-Driven Development

This project follows the **Spec-Driven Development (SDD)** methodology using GitHub Spec-Kit.

### Key Locations

| Path | Purpose |
|------|---------|
| `.specify/memory/constitution.md` | Non-negotiable project principles |
| `.specify/templates/` | Templates for spec, plan, tasks |
| `specs/` | Feature specifications |
| `.cursor/rules/` | Cursor slash-command rules |
| `.github/prompts/` | **VS Code** slash-command prompts |
| `.github/agents/` | **VS Code** custom agents |
| `.github/instructions/` | **VS Code** file-specific coding standards |

### Workflow Commands

Type `/` in VS Code Copilot Chat to access these prompts:

| Command | Prompt File | Description |
|---------|-------------|-------------|
| `/speckit.constitution` | `.github/prompts/speckit.constitution.prompt.md` | View/update project principles |
| `/speckit.specify` | `.github/prompts/speckit.specify.prompt.md` | Create feature specification |
| `/speckit.clarify` | `.github/prompts/speckit.clarify.prompt.md` | Resolve ambiguities |
| `/speckit.plan` | `.github/prompts/speckit.plan.prompt.md` | Create technical plan |
| `/speckit.tasks` | `.github/prompts/speckit.tasks.prompt.md` | Generate task breakdown |
| `/speckit.analyze` | `.github/prompts/speckit.analyze.prompt.md` | Cross-artifact consistency check |
| `/speckit.implement` | `.github/prompts/speckit.implement.prompt.md` | Execute tasks |

### VS Code Custom Agents

Select from the agent picker in VS Code Copilot Chat:

| Agent | File | Use When |
|-------|------|----------|
| Spec-Kit Researcher | `.github/agents/speckit-researcher.agent.md` | Exploring codebase, reading specs (read-only) |
| Spec-Kit Implementer | `.github/agents/speckit-implementer.agent.md` | Executing tasks.md breakdowns |

### VS Code File Instructions (Auto-Applied)

These instructions are automatically injected when editing matching files:

| Instruction | Applies To | Covers |
|-------------|-----------|--------|
| `python-standards` | `**/*.py` | Async patterns, type hints, MCP anti-patterns |
| `mcp-server` | `mcp_servers/**` | FastMCP 3.4.2, `_carrier()`, list unwrapping |
| `hub-backend` | `apps/hub-backend/**` | LangGraph, MCPClientPool, SSE, xhtml2pdf |
| `react-frontend` | `apps/*/src/**/*.{ts,tsx}` | TypeScript strict, SSE streaming, polling |
| `spec-workflow` | `specs/**` | SDD artifact format and status conventions |

## Constitution Summary

Before making changes, review `.specify/memory/constitution.md`. Key principles:

### Must Follow
- **1-to-1 MCP Server Mapping**: Each enterprise system has its own MCP server
- **Protocol Boundaries**: Hub never talks directly to APIs, always through MCP
- **Schema Isolation**: Each app uses its own PostgreSQL schema
- **Async-First**: All database and network operations use async/await
- **Type Safety**: Python uses type hints, TypeScript uses strict mode
- **OpenTelemetry**: Every service must be instrumented

### Prohibited
- ❌ Synchronous database drivers
- ❌ Global state for database connections
- ❌ `print()` for logging (use structured logging)
- ❌ Committing `.env` files or secrets
- ❌ `any` type in TypeScript without justification

## Feature Status

| Feature | Status | Next Action |
|---------|--------|-------------|
| 001-architecture | DONE | - |
| 002-simulated-products | SPEC | Run /speckit.implement |
| 003-mcp-servers | SPEC | Depends on 002 |
| 004-agentic-hub | SPEC | Depends on 002, 003 |
| 005-azure-deployment | SPEC | Depends on all |

## When Starting Work

1. Read the constitution: `.specify/memory/constitution.md`
2. Check feature status in `specs/README.md`
3. Load the relevant spec files for your feature
4. Follow task order in `tasks.md`
5. Mark tasks complete as you finish them

## Code Style

### Python
```python
# Use type hints
async def get_account(account_id: str) -> Account:
    ...

# Use Pydantic for validation
class AccountCreate(BaseModel):
    name: str
    industry: str | None = None
```

### TypeScript
```typescript
// Use strict types
interface Account {
  id: string;
  name: string;
  industry?: string;
}

// Use functional components
export function AccountGrid({ accounts }: { accounts: Account[] }) {
  ...
}
```

## Testing Requirements

- Unit tests for business logic
- Integration tests for API endpoints
- Contract tests for MCP tools
- Coverage target: 80%

## Commit Convention

Use Conventional Commits:
- `feat(phase2/salesforce): add account CRUD endpoints`
- `fix(mcp/sap): handle null inventory quantity`
- `docs(spec): update architecture ADRs`
- `test(hub): add integration tests for chat endpoint`
