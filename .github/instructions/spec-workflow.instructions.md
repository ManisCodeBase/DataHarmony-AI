---
description: "Use when writing or reviewing spec documents, plans, or task breakdowns in the specs/ directory — covers the SDD workflow, required sections, and artifact format rules."
applyTo: "specs/**"
---

# Spec-Driven Development (SDD) Standards

Applies to all files in `specs/`.

## Workflow Order (Strictly Enforced)

```
/speckit.specify  →  /speckit.clarify  →  /speckit.plan  →  /speckit.tasks  →  /speckit.analyze  →  /speckit.implement
```

Each step produces an artifact that feeds the next. Never skip steps.

## Directory Structure

```
specs/{NNN}-{feature-slug}/
├── spec.md      ← WHAT to build (no tech stack)
├── plan.md      ← HOW to build it (tech decisions)
└── tasks.md     ← Ordered task breakdown
```

Feature IDs are zero-padded 3-digit numbers (001, 002, ..., 007).

## spec.md Required Sections

1. Header (Feature ID, Status, Dates)
2. Overview (Purpose, Background, Goals, Non-Goals)
3. User Stories — each with Acceptance Criteria and Edge Cases
4. Functional Requirements — table format with ID, Requirement, Priority
5. Non-Functional Requirements
6. Dependencies
7. Clarifications (added by `/speckit.clarify` with date)

**spec.md must NOT contain tech stack decisions.** Those belong in plan.md.

## plan.md Required Sections

1. Constitution Compliance Checklist
2. Technical Overview with Mermaid architecture diagram
3. Technology Stack tables (Backend, Frontend, Infrastructure)
4. Key Technical Decisions table (Decision, Choice, Rationale, Alternatives)
5. API Design
6. Data Models
7. Testing Strategy
8. Risks & Mitigations

## tasks.md Required Conventions

- Tasks organized by user story
- Each task has: File(s), Description, Acceptance, subtask checkboxes
- Parallel tasks marked `[P]`
- Dependencies marked `(depends on T###)`
- Checkpoint after each user story group
- Execution wave DAG as Mermaid diagram
- Task summary table with Status column

## Status Values

| Status | Meaning |
|--------|---------|
| `[SPEC]` | spec.md created, not yet planned |
| `[PLAN]` | plan.md created, not yet tasked |
| `[TASKS]` | tasks.md created, not yet implemented |
| `[IN PROGRESS]` | Currently being implemented |
| `[DONE ✓]` | Fully implemented and verified |

## Constitution Reference

Before creating any spec artifact, read [constitution.md](../.specify/memory/constitution.md) to understand what principles must be honored.
