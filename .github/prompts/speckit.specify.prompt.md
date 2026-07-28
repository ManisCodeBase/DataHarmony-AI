---
description: "Create a feature specification — define what to build (requirements, user stories, acceptance criteria). Use BEFORE planning or implementation."
name: "speckit.specify"
argument-hint: "e.g. 'Build a new dashboard feature 007' or 'Create spec for Azure deployment'"
agent: "agent"
tools: [read, edit, search]
---

# /speckit.specify

Define what to build. Focus on **what** and **why** — NOT the tech stack.

## Instructions

1. **Identify Feature**:
   - Get feature number (e.g., 007) and name from the argument
   - Locate or create `specs/{NNN}-{feature-slug}/`

2. **Read Constraints**:
   - Read [constitution.md](./.specify/memory/constitution.md) for project principles

3. **Gather Requirements**:
   - User stories (As a... I want... So that...)
   - Acceptance criteria for each story
   - Functional requirements (table with ID, Requirement, Priority)
   - Non-functional requirements
   - Dependencies on other features

4. **Create `spec.md`** using the template:
   - Read [spec-template.md](./.specify/templates/spec-template.md)
   - Fill all sections
   - Do NOT include tech stack details in the spec

5. **Validate**:
   - All user stories have acceptance criteria
   - Requirements are testable and measurable
   - Dependencies are identified

## Output Location
`specs/{NNN}-{feature-slug}/spec.md`

## Templates
- [spec-template.md](./.specify/templates/spec-template.md)
- [constitution.md](./.specify/memory/constitution.md)

## Existing Specs
- [001-architecture](./specs/001-architecture/)
- [002-simulated-products](./specs/002-simulated-products/)
- [003-mcp-servers](./specs/003-mcp-servers/)
- [004-agentic-hub](./specs/004-agentic-hub/)
- [005-azure-deployment](./specs/005-azure-deployment/)
- [006-true-agentic-system](./specs/006-true-agentic-system/)
