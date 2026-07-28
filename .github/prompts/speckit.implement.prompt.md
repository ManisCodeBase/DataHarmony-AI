---
description: "Execute tasks from the task breakdown to implement a feature — works through tasks in dependency order, validates quality gates, marks tasks complete. Run after speckit.tasks."
name: "speckit.implement"
argument-hint: "e.g. 'implement feature 007' or 'continue 006-true-agentic-system from T005'"
agent: "agent"
tools: [read, edit, search, execute, todo]
---

# /speckit.implement

Execute all tasks to build the feature according to the plan. Work through tasks in dependency order.

## Instructions

1. **Validate Prerequisites** — if any are missing, stop and tell the user to run the appropriate command first:
   - [constitution.md](./.specify/memory/constitution.md) ← must exist
   - `specs/{feature}/spec.md` ← must exist
   - `specs/{feature}/plan.md` ← must exist
   - `specs/{feature}/tasks.md` ← must exist

2. **Load Context**:
   - Read constitution for non-negotiable principles
   - Read spec for acceptance criteria
   - Read plan for technical approach and stack decisions
   - Read tasks for execution order and file paths

3. **Build Task List**:
   - Create a todo list from tasks.md before starting
   - Identify the starting task (from argument or T001)

4. **Execute Tasks in Order**:
   - Follow `(depends on T###)` dependency markers strictly
   - Execute `[P]` tasks together in parallel where possible
   - Mark each task `[x]` in tasks.md immediately upon completion
   - Stop at each **Checkpoint** to validate before proceeding

5. **For Each Task**:
   - Create or modify the specified files
   - Follow ALL constitution principles (async, type hints, no secrets, etc.)
   - Add/update tests as specified
   - Run linter/type-checker after each major task

6. **Quality Gates** (enforce after each user story checkpoint):
   - No Python type errors (`mypy` or Pylance)
   - No TypeScript errors (`tsc --noEmit`)
   - Linters pass
   - Acceptance criteria from spec are verifiable

## Critical Constraints from Constitution
- **Async-First**: Use `async/await` for ALL I/O — never sync DB drivers
- **Protocol Boundary**: Hub NEVER calls enterprise APIs directly — only through MCP
- **MCP Context**: Use `_carrier(ctx)` helper — NEVER `ctx.meta` directly
- **PDF**: Use `xhtml2pdf` — NEVER WeasyPrint
- **List tools**: Unwrap `result.get("items", result)` for paginated responses
- **No Hardcoded Secrets**: Use `.env` files in dev, Azure Key Vault in prod

## Reference Files
- [constitution.md](./.specify/memory/constitution.md)
- [AGENTS.md](./AGENTS.md)
- [ARCHITECTURE.md](./docs/ARCHITECTURE.md)
