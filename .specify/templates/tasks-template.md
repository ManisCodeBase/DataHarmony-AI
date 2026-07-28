# {Feature Name} - Task Breakdown

**Feature ID:** {NNN}-{feature-slug}  
**Spec Reference:** [spec.md](./spec.md)  
**Plan Reference:** [plan.md](./plan.md)  
**Status:** [TASKS] | [IN PROGRESS] | [DONE]  
**Created:** {YYYY-MM-DD}  
**Updated:** {YYYY-MM-DD}

---

## Task Legend

- `[ ]` - Not started
- `[~]` - In progress
- `[x]` - Completed
- `[P]` - Can run in parallel with adjacent `[P]` tasks
- `(depends on T###)` - Has explicit dependency

---

## User Story 1: {US-NNN-01 Title}

### Checkpoint: Validate US-1 independently before proceeding

#### T001: {Task Title}
- **File(s):** `{path/to/file.py}`
- **Description:** {What needs to be done}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 1.1
- [ ] Subtask 1.2
- [ ] Subtask 1.3

#### T002: {Task Title} `[P]`
- **File(s):** `{path/to/file.ts}`
- **Description:** {What needs to be done}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 2.1
- [ ] Subtask 2.2

#### T003: {Task Title} `[P]`
- **File(s):** `{path/to/file.tsx}`
- **Description:** {What needs to be done}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 3.1

#### T004: {Task Title} `(depends on T001, T002, T003)`
- **File(s):** `{path/to/file.py}`
- **Description:** {Integration task after parallel tasks complete}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 4.1
- [ ] Subtask 4.2

---

## User Story 2: {US-NNN-02 Title}

### Checkpoint: Validate US-2 independently

#### T005: {Task Title} `(depends on T004)`
- **File(s):** `{path/to/file.py}`
- **Description:** {What needs to be done}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 5.1

#### T006: {Task Title}
- **File(s):** `{path/to/tests/test_*.py}`
- **Description:** {Test task}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 6.1 - Write unit tests
- [ ] Subtask 6.2 - Write integration tests

---

## User Story 3: {US-NNN-03 Title}

### Checkpoint: Validate US-3 independently

#### T007: {Task Title} `[P]`
- **File(s):** `{path/to/file.py}`
- **Description:** {What needs to be done}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 7.1

#### T008: {Task Title} `[P]`
- **File(s):** `{path/to/file.py}`
- **Description:** {What needs to be done}
- **Acceptance:** {How to verify completion}
- [ ] Subtask 8.1

---

## Final Integration & Validation

#### T-FINAL-01: Integration Testing
- **File(s):** `tests/integration/`
- **Description:** Run full integration test suite
- **Acceptance:** All integration tests pass
- [ ] Run integration tests
- [ ] Verify OpenTelemetry traces appear
- [ ] Check health endpoints respond correctly

#### T-FINAL-02: Documentation Update
- **File(s):** `docs/`, `README.md`
- **Description:** Update documentation with any changes
- **Acceptance:** Documentation reflects implementation
- [ ] Update API documentation
- [ ] Update architecture diagrams if needed
- [ ] Update README with any new setup steps

#### T-FINAL-03: Code Review & Cleanup
- **Description:** Final code review and cleanup
- **Acceptance:** PR approved and merged
- [ ] Remove debug statements
- [ ] Ensure no TODO comments remain
- [ ] Run linters and formatters
- [ ] Create pull request

---

## Task Summary

| Status | Count |
|--------|-------|
| Total Tasks | {N} |
| Completed | {N} |
| In Progress | {N} |
| Not Started | {N} |

---

## Execution Wave DAG

```mermaid
flowchart LR
    subgraph Wave1 [Wave 1 - Setup]
        T001
    end
    subgraph Wave2 [Wave 2 - Parallel]
        T002
        T003
    end
    subgraph Wave3 [Wave 3 - Integration]
        T004
    end
    subgraph Wave4 [Wave 4 - Testing]
        T005
        T006
    end
    
    T001 --> T002
    T001 --> T003
    T002 --> T004
    T003 --> T004
    T004 --> T005
    T004 --> T006
```

---

## Notes

- Tasks marked `[P]` can be executed in parallel to optimize development time
- Each User Story checkpoint validates that the story works independently
- Always run tests after completing each user story section
