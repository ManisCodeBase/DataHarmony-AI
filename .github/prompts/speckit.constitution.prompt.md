---
description: "View or update the project constitution — non-negotiable principles and coding standards for this project"
name: "speckit.constitution"
argument-hint: "e.g. 'create principles focused on async-first patterns' or 'update performance requirements'"
agent: "agent"
tools: [read, edit, search]
---

# /speckit.constitution

View or update the project's governing principles and development guidelines.

## Instructions

1. **Read Current Constitution**:
   - Check [constitution.md](./.specify/memory/constitution.md)
   - Display current principles

2. **If Creating or Updating**:
   - Gather: code quality, testing, security, performance, UX, technology constraints
   - Write to `.specify/memory/constitution.md`
   - Include quality gates for each development phase

3. **Constitution Sections Required**:
   - Architecture Principles
   - Code Quality Standards
   - Testing Requirements
   - Observability Standards
   - Security Constraints
   - Performance Requirements
   - UX Consistency
   - Technology Constraints

## Output Location
`.specify/memory/constitution.md`

## Current Project Constitution
[constitution.md](./.specify/memory/constitution.md)
