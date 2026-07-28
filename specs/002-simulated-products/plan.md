# Simulated Enterprise Products - Technical Plan

**Feature ID:** 002-simulated-products  
**Spec Reference:** [spec.md](./spec.md)  
**Status:** [PLAN]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## 1. Constitution Compliance Check

- [x] Architecture principles followed (schema isolation per application)
- [x] Code quality standards will be met (type hints, async-first, Pydantic validation)
- [x] Testing requirements understood (unit tests for business logic, integration tests for APIs)
- [x] Observability standards included (OpenTelemetry auto-instrumentation)
- [x] Security constraints addressed (input validation, parameterized queries)

---

## 2. Technical Overview

### 2.1 Solution Summary
Build 4 independent full-stack applications (8 services total: 4 backends + 4 frontends). Each application follows the same technical patterns but with domain-specific data models and UI.

### 2.2 Architecture Diagram

```mermaid
flowchart TB
    subgraph Salesforce [Salesforce Simulation]
        sfFE[React Frontend<br/>port 3001] --> sfAPI[FastAPI Backend<br/>port 8001]
        sfAPI --> sfSchema[(salesforce schema)]
    end
    
    subgraph SAP [SAP Simulation]
        sapFE[React Frontend<br/>port 3002] --> sapAPI[FastAPI Backend<br/>port 8002]
        sapAPI --> sapSchema[(sap schema)]
    end
    
    subgraph Workday [Workday Simulation]
        wdFE[React Frontend<br/>port 3003] --> wdAPI[FastAPI Backend<br/>port 8003]
        wdAPI --> wdSchema[(workday schema)]
    end
    
    subgraph Jira [Jira Simulation]
        jiraFE[React Frontend<br/>port 3004] --> jiraAPI[FastAPI Backend<br/>port 8004]
        jiraAPI --> jiraSchema[(jira schema)]
    end
    
    sfSchema --> PG[(PostgreSQL)]
    sapSchema --> PG
    wdSchema --> PG
    jiraSchema --> PG
```

---

## 3. Technology Stack

### 3.1 Backend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Framework | FastAPI | ≥0.111 | REST API framework |
| Server | Uvicorn | ≥0.30 | ASGI server |
| ORM | SQLAlchemy | ≥2.0 | Async database access |
| DB Driver | asyncpg | ≥0.29 | Async PostgreSQL |
| Migrations | Alembic | ≥1.13 | Schema migrations |
| Validation | Pydantic | ≥2.7 | Request/response models |
| Observability | azure-monitor-opentelemetry | latest | Tracing |

### 3.2 Frontend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Framework | React | 18 | UI library |
| Language | TypeScript | 5 | Type safety |
| Build | Vite | 5 | Development server |
| Styling | Tailwind CSS | 3 | Utility-first CSS |
| Data Fetching | TanStack Query | 5 | Polling and caching |
| Tables | TanStack Table | 8 | Data grids |
| Icons | Lucide React | latest | Icon library |
| Dates | date-fns | 3 | Date formatting |

---

## 4. Backend Structure (Per Application)

```
apps/{system}-backend/
├── Dockerfile
├── requirements.txt
├── .env.example
├── main.py              ← FastAPI app, middleware, routers
├── database.py          ← Async engine, session factory
├── models.py            ← SQLAlchemy ORM models
├── schemas.py           ← Pydantic request/response
├── seed.py              ← Seed data script
└── routers/
    ├── {resource_1}.py  ← CRUD router
    ├── {resource_2}.py
    └── health.py        ← Health check
```

### 4.1 Standard FastAPI Main Pattern

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from shared.otel.setup import init_telemetry

tracer = init_telemetry("{system}-api")
app = FastAPI(title="{System} Simulation API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
```

---

## 5. Frontend Structure (Per Application)

```
apps/{system}-frontend/
├── index.html
├── vite.config.ts
├── tailwind.config.ts
├── staticwebapp.config.json
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/
│   │   └── {system}Api.ts        ← fetch wrappers
│   ├── components/
│   │   ├── Dashboard/
│   │   ├── DataGrid/
│   │   │   └── LiveGrid.tsx      ← 3s polling grid
│   │   ├── DetailPanel/
│   │   └── Modals/
│   ├── hooks/
│   │   └── usePolling.ts
│   └── types/
│       └── index.ts
```

### 5.1 Live Polling Pattern

```typescript
import { useQuery } from "@tanstack/react-query";

export function usePollingData<T>(
  queryKey: string[],
  fetchFn: () => Promise<T>,
  intervalMs = 3000
) {
  return useQuery({
    queryKey,
    queryFn: fetchFn,
    refetchInterval: intervalMs,
    staleTime: 0,
  });
}
```

---

## 6. API Design

### 6.1 Standard Endpoints Per Resource

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/{resources}` | List all (with pagination) |
| GET | `/api/{resources}/{id}` | Get single by ID |
| POST | `/api/{resources}` | Create new |
| PUT | `/api/{resources}/{id}` | Update existing |
| DELETE | `/api/{resources}/{id}` | Delete (soft or hard) |
| GET | `/api/health` | Health check |

### 6.2 Response Patterns

```python
# List response
{"items": [...], "total": 100, "page": 1, "size": 20}

# Single response
{"id": "...", "name": "...", ...}

# Error response
{"detail": "Resource not found"}
```

---

## 7. Seed Data Strategy

| Application | Resource | Seed Count |
|-------------|----------|------------|
| Salesforce | accounts | 15 |
| Salesforce | contacts | 30 |
| Salesforce | opportunities | 25 |
| Salesforce | activities | 10 |
| SAP | materials | 20 |
| SAP | inventory | 20 |
| SAP | purchase_orders | 15 |
| SAP | vendors | 10 |
| Workday | employees | 20 |
| Workday | departments | 5 |
| Workday | leave_requests | 15 |
| Workday | payroll_records | 20 |
| Jira | projects | 3 |
| Jira | issues | 30 |
| Jira | sprints | 4 |
| Jira | comments | 20 |

All seed scripts use `INSERT ... ON CONFLICT DO NOTHING` for idempotency.

---

## 8. Testing Strategy

### 8.1 Unit Tests
- Business logic in utility functions
- Pydantic schema validation
- Coverage target: 80%

### 8.2 Integration Tests
- API endpoint tests with test database
- CRUD operation verification
- Response schema validation

### 8.3 Frontend Tests
- Component rendering tests
- Hook behavior tests

---

## 9. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Schema conflicts | Low | High | Strict schema isolation |
| Seed data inconsistency | Medium | Medium | Idempotent scripts |
| Frontend polling overhead | Low | Low | Configurable interval |

---

## Plan Review Checklist

- [x] Plan aligns with project constitution
- [x] All spec requirements are addressed
- [x] Architecture is documented
- [x] API contracts are defined
- [x] Testing strategy is clear
- [x] Risks are identified and mitigated
