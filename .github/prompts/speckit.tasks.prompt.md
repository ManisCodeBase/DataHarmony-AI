---
description: "Generate an actionable task breakdown from the technical plan — ordered tasks by user story with dependencies, file paths, and acceptance criteria. Run after speckit.plan."
name: "speckit.tasks"
argument-hint: "e.g. 'generate tasks for feature 007' or 'break down 006-true-agentic-system'"
agent: "agent"
tools: [read, edit, search]
---

# /speckit.tasks

Break down the technical plan into specific, ordered, actionable tasks with dependency tracking.

## Instructions

1. **Load Prerequisites**:
   - Read `specs/{feature}/spec.md` for user stories
   - Read `specs/{feature}/plan.md` for technical approach

2. **Generate Task Breakdown**:
   - Organize tasks by user story
   - Each task must be completable in a single session
   - Include specific file paths for every task
   - Mark parallelizable tasks with `[P]`
   - Mark dependencies with `(depends on T###)`

3. **Create `tasks.md`** using the template:
   - Read [tasks-template.md](./.specify/templates/tasks-template.md)
   - Include a checkpoint after each user story group
   - Add an execution-wave DAG diagram in Mermaid
   - Include a task summary table with status column

4. **Task Format** (strictly follow):
   ```markdown
   #### T001: Task Title
   - **File(s):** `path/to/file.py`
   - **Description:** What needs to be done
   - **Acceptance:** How to verify completion
   - [ ] Subtask 1
   - [ ] Subtask 2
   ```

5. **Dependency Rules**:
   - Schema/DB tasks must precede API tasks
   - API tasks must precede frontend tasks
   - Tests are co-located with the task they test (not a separate wave)

## Output Location
`specs/{feature}/tasks.md`

## Templates
- [tasks-template.md](./.specify/templates/tasks-template.md)
- [spec-template.md](./.specify/templates/spec-template.md)
