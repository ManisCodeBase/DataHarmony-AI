---
description: "Cross-artifact consistency check — verify spec, plan, and tasks align with the constitution before implementation. Run after speckit.tasks."
name: "speckit.analyze"
argument-hint: "e.g. 'analyze feature 007' or 'verify 006-true-agentic-system readiness'"
agent: "agent"
tools: [read, search]
---

# /speckit.analyze

Analyze all spec artifacts for consistency, completeness, and constitution alignment before implementation begins.

## Instructions

1. **Load All Artifacts**:
   - [constitution.md](./.specify/memory/constitution.md)
   - `specs/{feature}/spec.md`
   - `specs/{feature}/plan.md`
   - `specs/{feature}/tasks.md`

2. **Constitution Alignment Check**:
   - Does the plan follow all architecture principles (1-to-1 MCP, protocol boundaries)?
   - Are async-first and type safety standards addressed?
   - Is the testing strategy adequate (unit + integration + contract)?
   - Are observability requirements (OpenTelemetry) covered?
   - Are security constraints (no hardcoded secrets, Pydantic validation) followed?

3. **Cross-Artifact Consistency**:
   - Every user story from spec.md has corresponding tasks in tasks.md
   - Every task traces back to a requirement in spec.md
   - Tech stack in plan.md matches mandated project stack
   - File paths in tasks.md are consistent with project structure

4. **Coverage Analysis**:
   - All acceptance criteria have tests planned
   - All new APIs have error handling tasks
   - All new components have observability (health endpoints, spans)
   - Edge cases from spec are handled in tasks

5. **Generate Analysis Report**:
   - List gaps and inconsistencies with specific references
   - Suggest concrete fixes for each gap
   - Rate overall readiness: **Ready** / **Needs Work** / **Blocked**
   - If Blocked: list what must be resolved before `/speckit.implement`

## Output
Analysis report printed to chat (not saved to file unless user requests it).
