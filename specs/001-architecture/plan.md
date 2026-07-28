# Architecture Foundation - Technical Plan

**Feature ID:** 001-architecture  
**Spec Reference:** [spec.md](./spec.md)  
**Status:** [DONE]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## 1. Constitution Compliance Check

- [x] Architecture principles followed (1-to-1 MCP mapping, protocol boundaries)
- [x] Code quality standards will be met (type hints, async-first)
- [x] Testing requirements understood (unit, integration, contract)
- [x] Observability standards included (OpenTelemetry instrumentation)
- [x] Security constraints addressed (no hardcoded secrets, input validation)

---

## 2. Technical Overview

### 2.1 Solution Summary
This phase produces documentation and decisions only — no code is written. The deliverables are:
1. `docs/ARCHITECTURE.md` - Complete system architecture document
2. `spec/phase1-architecture/SPEC.md` - ADRs and repository structure
3. Shared module stubs in `shared/otel/`

### 2.2 Architecture Diagram

```mermaid
flowchart TB
    subgraph cloudflare [Cloudflare DNS manibuildsai.com]
        hubDNS[hub.manibuildsai.com]
        sfDNS[salesforce.manibuildsai.com]
        sapDNS[sap.manibuildsai.com]
        wdDNS[workday.manibuildsai.com]
        jiraDNS[jira.manibuildsai.com]
    end

    subgraph swa [Azure Static Web Apps]
        hubFE[Hub React Dashboard]
        sfFE[Salesforce Sim UI]
        sapFE[SAP Sim UI]
        wdFE[Workday Sim UI]
        jiraFE[Jira Sim UI]
    end

    subgraph aca [Azure Container Apps]
        hubAPI[Hub LangGraph FastAPI]
        sfAPI[Salesforce FastAPI]
        sapAPI[SAP FastAPI]
        wdAPI[Workday FastAPI]
        jiraAPI[Jira FastAPI]
        mcpSf[MCP Server Salesforce]
        mcpSap[MCP Server SAP]
        mcpWd[MCP Server Workday]
        mcpJira[MCP Server Jira]
    end

    subgraph local [Local Developer Machine]
        mcpLocal[MCP Server Local Stdio]
        localPG[(Local PostgreSQL)]
    end

    subgraph azure [Azure Data Tier]
        azurePG[(PostgreSQL Flexible Server)]
        aoai[Azure OpenAI GPT-4o]
        appInsights[Application Insights]
    end

    hubDNS --> hubFE --> hubAPI
    hubAPI --> mcpLocal --> localPG
    hubAPI --> mcpSf --> sfAPI --> azurePG
    hubAPI --> mcpSap --> sapAPI --> azurePG
    hubAPI --> mcpWd --> wdAPI --> azurePG
    hubAPI --> mcpJira --> jiraAPI --> azurePG
    hubAPI --> aoai
    hubAPI --> appInsights
```

### 2.3 Key Technical Decisions

| Decision | Choice | Rationale | Alternatives Considered |
|----------|--------|-----------|------------------------|
| MCP Server Mapping | 1-to-1 per system | Clean namespace isolation, independent deployment | Combined servers (rejected for complexity) |
| Compute Platform | Azure Container Apps | SSE support, scale-to-zero | Azure Functions (rejected: 230s timeout limit) |
| Database Strategy | Schema-per-spoke | Cost efficient, logical isolation | Separate DB instances (rejected: cost) |
| Observability | OpenTelemetry → Azure Monitor | Native Azure integration | Datadog, Jaeger (rejected: cost/complexity) |
| PDF Generation | WeasyPrint | Pure Python, good CSS support | reportlab, pdfkit (rejected: complexity) |

---

## 3. Technology Stack

### 3.1 Backend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Runtime | Python | 3.12+ | LangGraph ecosystem compatibility |
| API Framework | FastAPI | ≥0.111 | Async support, auto OpenAPI docs |
| MCP Framework | FastMCP | ≥0.9 | Official MCP Python implementation |
| AI Orchestration | LangGraph | ≥0.2 | Stateful agent workflows |
| ORM | SQLAlchemy | ≥2.0 | Async database access |
| Database Driver | asyncpg | ≥0.29 | Async PostgreSQL driver |

### 3.2 Frontend

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| Framework | React | 18 | UI framework |
| Language | TypeScript | 5 | Type safety |
| Build Tool | Vite | 5 | Fast HMR, modern bundling |
| Styling | Tailwind CSS | 3 | Utility-first styling |
| Data Fetching | TanStack Query | 5 | Polling and caching |

### 3.3 Infrastructure

| Component | Technology | Purpose |
|-----------|------------|---------|
| Container Hosting | Azure Container Apps | Scale-to-zero backend hosting |
| Static Hosting | Azure Static Web Apps | Frontend hosting |
| Database | PostgreSQL Flexible Server | Shared database with schema isolation |
| AI | Azure OpenAI | GPT-4o for agent workflows |
| Observability | Azure Application Insights | Distributed tracing |
| DNS/CDN | Cloudflare | DNS routing and CDN |

---

## 4. Component Inventory

| # | Component | Type | Directory | Azure Host | Phase |
|---|-----------|------|-----------|------------|-------|
| 1 | Hub Frontend | React SPA | `apps/hub-frontend/` | Static Web App | 4 |
| 2 | Hub Backend | FastAPI + LangGraph | `apps/hub-backend/` | Container App | 4 |
| 3 | Salesforce Frontend | React SPA | `apps/salesforce-frontend/` | Static Web App | 2 |
| 4 | Salesforce Backend | FastAPI | `apps/salesforce-backend/` | Container App | 2 |
| 5 | SAP Frontend | React SPA | `apps/sap-frontend/` | Static Web App | 2 |
| 6 | SAP Backend | FastAPI | `apps/sap-backend/` | Container App | 2 |
| 7 | Workday Frontend | React SPA | `apps/workday-frontend/` | Static Web App | 2 |
| 8 | Workday Backend | FastAPI | `apps/workday-backend/` | Container App | 2 |
| 9 | Jira Frontend | React SPA | `apps/jira-frontend/` | Static Web App | 2 |
| 10 | Jira Backend | FastAPI | `apps/jira-backend/` | Container App | 2 |
| 11 | MCP Server Local | FastMCP Stdio | `mcp_servers/local/` | Developer machine | 3 |
| 12 | MCP Server Salesforce | FastMCP SSE | `mcp_servers/salesforce/` | Container App | 3 |
| 13 | MCP Server SAP | FastMCP SSE | `mcp_servers/sap/` | Container App | 3 |
| 14 | MCP Server Workday | FastMCP SSE | `mcp_servers/workday/` | Container App | 3 |
| 15 | MCP Server Jira | FastMCP SSE | `mcp_servers/jira/` | Container App | 3 |

---

## 5. Repository Structure

```
AgenticAI_With_MCP_for_Report_Generation/
├── .specify/                    ← Spec-Kit configuration
│   ├── memory/
│   │   └── constitution.md
│   ├── templates/
│   └── scripts/
├── specs/                       ← Feature specifications
│   ├── 001-architecture/
│   ├── 002-simulated-products/
│   ├── 003-mcp-servers/
│   ├── 004-agentic-hub/
│   └── 005-azure-deployment/
├── spec/                        ← Legacy phase specs (preserved)
│   └── phase{1-5}*/
├── docs/
│   └── ARCHITECTURE.md
├── apps/
│   ├── hub-{frontend,backend}/
│   ├── salesforce-{frontend,backend}/
│   ├── sap-{frontend,backend}/
│   ├── workday-{frontend,backend}/
│   └── jira-{frontend,backend}/
├── mcp_servers/
│   ├── local/
│   ├── salesforce/
│   ├── sap/
│   ├── workday/
│   └── jira/
├── shared/
│   ├── otel/
│   ├── schemas/
│   └── db/
└── infra/
    ├── bicep/
    ├── docker/
    └── cloudflare/
```

---

## 6. Naming Conventions

| Artifact | Convention | Example |
|----------|-----------|---------|
| Python files | `snake_case.py` | `salesforce_api.py` |
| React components | `PascalCase.tsx` | `AccountGrid.tsx` |
| FastAPI routes | `/api/{resource}` (plural) | `/api/accounts` |
| MCP tool names | `{system}__{verb}_{noun}` | `salesforce__create_account` |
| DB tables | `{schema}.{noun}_plural` | `salesforce.accounts` |
| Docker images | `{component}-{env}` | `salesforce-api-prod` |
| Azure resources | `{type}-{component}-{env}` | `aca-salesforce-api-prod` |

---

## 7. Observability Plan

### 7.1 Trace Propagation
- All services use OpenTelemetry SDK
- W3C `traceparent` header propagated through all hops
- Azure Application Insights as the backend

### 7.2 Service Names
- `{system}-api` for FastAPI backends
- `{system}-mcp-server` for MCP servers
- `hub-api` for the LangGraph Hub

---

## 8. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Architecture too complex | Medium | High | Documented ADRs, clear boundaries |
| Scale-to-zero cold starts | High | Medium | Documented 3-5s budget, warm-up patterns |
| Shared DB as bottleneck | Low | Medium | Schema isolation, connection pooling |

---

## Plan Review Checklist

- [x] Plan aligns with project constitution
- [x] All spec requirements are addressed
- [x] Architecture is documented
- [x] Component inventory is complete
- [x] Naming conventions defined
- [x] Observability strategy clear
- [x] Risks are identified and mitigated
