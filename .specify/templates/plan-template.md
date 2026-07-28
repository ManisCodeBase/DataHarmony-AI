# {Feature Name} - Technical Plan

**Feature ID:** {NNN}-{feature-slug}  
**Spec Reference:** [spec.md](./spec.md)  
**Status:** [PLAN] | [IN PROGRESS] | [DONE]  
**Created:** {YYYY-MM-DD}  
**Updated:** {YYYY-MM-DD}

---

## 1. Constitution Compliance Check

Before implementation, verify alignment with project principles:

- [ ] Architecture principles followed (1-to-1 MCP mapping, protocol boundaries)
- [ ] Code quality standards will be met (type hints, async-first)
- [ ] Testing requirements understood (unit, integration, contract)
- [ ] Observability standards included (OpenTelemetry instrumentation)
- [ ] Security constraints addressed (no hardcoded secrets, input validation)

---

## 2. Technical Overview

### 2.1 Solution Summary
{High-level description of the technical approach}

### 2.2 Architecture Diagram

```mermaid
{Architecture diagram showing components and data flow}
```

### 2.3 Key Technical Decisions

| Decision | Choice | Rationale | Alternatives Considered |
|----------|--------|-----------|------------------------|
| {Decision 1} | {Choice} | {Why} | {What else was considered} |
| {Decision 2} | {Choice} | {Why} | {What else was considered} |

---

## 3. Technology Stack

### 3.1 Backend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| {Component} | {Tech} | {Ver} | {Purpose} |

### 3.2 Frontend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| {Component} | {Tech} | {Ver} | {Purpose} |

### 3.3 Infrastructure

| Component | Technology | Purpose |
|-----------|------------|---------|
| {Component} | {Tech} | {Purpose} |

---

## 4. Data Model

### 4.1 Database Schema

```sql
{Schema definition}
```

### 4.2 Entity Relationships

```mermaid
erDiagram
    {Entity relationships}
```

### 4.3 Data Migration Strategy
{How existing data will be migrated, if applicable}

---

## 5. API Design

### 5.1 Endpoints

| Method | Path | Description | Request | Response |
|--------|------|-------------|---------|----------|
| GET | /api/{resource} | {Description} | {Body} | {Response} |
| POST | /api/{resource} | {Description} | {Body} | {Response} |

### 5.2 API Contracts
See [contracts/api-spec.json](./contracts/api-spec.json)

---

## 6. Component Design

### 6.1 {Component Name}

**Responsibility:** {What this component does}

**Interface:**
```python
{Interface definition}
```

**Dependencies:**
- {Dependency 1}
- {Dependency 2}

### 6.2 {Component Name}

**Responsibility:** {What this component does}

**Interface:**
```typescript
{Interface definition}
```

---

## 7. Security Considerations

| Concern | Mitigation |
|---------|------------|
| {Security concern} | {How it's addressed} |
| {Security concern} | {How it's addressed} |

---

## 8. Observability Plan

### 8.1 Traces
- Span: `{span_name}` - {What it captures}
- Attributes: `{attribute}` - {Purpose}

### 8.2 Metrics
- `{metric_name}` - {What it measures}

### 8.3 Logs
- Log level: {level} - {When to use}

---

## 9. Testing Strategy

### 9.1 Unit Tests
- {What will be unit tested}
- Coverage target: {percentage}%

### 9.2 Integration Tests
- {What will be integration tested}
- Test database strategy: {approach}

### 9.3 Contract Tests
- {What contracts will be tested}

---

## 10. Implementation Phases

### Phase 0: Setup
- {Setup task}

### Phase 1: Core Implementation
- {Core task}

### Phase 2: Integration
- {Integration task}

### Phase 3: Refinement
- {Refinement task}

---

## 11. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| {Risk 1} | {H/M/L} | {H/M/L} | {Mitigation} |
| {Risk 2} | {H/M/L} | {H/M/L} | {Mitigation} |

---

## 12. Dependencies & Blockers

### 12.1 Technical Dependencies
- {Dependency and status}

### 12.2 External Dependencies
- {External dependency}

### 12.3 Known Blockers
- {Blocker and resolution plan}

---

## Plan Review Checklist

- [ ] Plan aligns with project constitution
- [ ] All spec requirements are addressed
- [ ] Architecture is documented
- [ ] API contracts are defined
- [ ] Security considerations addressed
- [ ] Testing strategy is clear
- [ ] Risks are identified and mitigated
