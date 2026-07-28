# Architecture Foundation - Specification

**Feature ID:** 001-architecture  
**Status:** [DONE]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## 1. Overview

### 1.1 Purpose
Define the complete system architecture, key design decisions (ADRs), and repository structure that all subsequent phases must follow. This is the foundation upon which all other features are built.

### 1.2 Background
This system demonstrates a 5-server MCP architecture where a central LangGraph Hub orchestrates CRUD operations across four simulated enterprise applications, with a dedicated MCP Server per application. The architecture must support education and demonstration purposes while maintaining production-grade patterns.

### 1.3 Goals
- Establish system topology with all components and their relationships
- Document Architecture Decision Records (ADRs) for every non-obvious choice
- Define repo monorepo layout and module boundaries
- Create shared conventions (naming, environment, OTel)
- Specify local development startup sequence

### 1.4 Non-Goals
- Implementation code for any component (that's for later phases)
- Cloud infrastructure provisioning (Phase 5)
- Detailed API contracts (defined in component phases)

---

## 2. User Stories

### US-001-01: System Understanding
**As a** developer joining the project  
**I want** a clear architecture document  
**So that** I can understand how all components fit together

#### Acceptance Criteria
- [x] Architecture document exists in `docs/ARCHITECTURE.md`
- [x] System topology diagram shows all 15 components
- [x] MCP Host → Client → Server relationships are clearly explained
- [x] Data flow for both read and write operations is documented

### US-001-02: Design Decision Clarity
**As a** developer making implementation choices  
**I want** documented ADRs for key decisions  
**So that** I understand the rationale and don't reverse important decisions

#### Acceptance Criteria
- [x] ADR-001: 1-to-1 MCP Server Per Application documented
- [x] ADR-002: Azure Container Apps over Functions explained
- [x] ADR-003: Schema-Per-Spoke on Shared PostgreSQL documented
- [x] ADR-004: OpenTelemetry → Azure App Insights explained
- [x] ADR-005: FastMCP for MCP Server Implementation documented
- [x] ADR-006: Polling for Spoke Live Verification Grid explained
- [x] ADR-007: WeasyPrint for PDF Report Generation documented

### US-001-03: Repository Navigation
**As a** developer working on a specific component  
**I want** a well-organized monorepo structure  
**So that** I can quickly find the code I need to work on

#### Acceptance Criteria
- [x] Directory structure documented with clear module boundaries
- [x] Naming conventions for all artifact types defined
- [x] Environment variable patterns established
- [x] Shared module locations specified

---

## 3. Functional Requirements

### 3.1 System Components

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| FR-001 | 15 components defined: 5 frontends, 5 backends, 5 MCP servers | Must | Done |
| FR-002 | Each component has a clear owner phase | Must | Done |
| FR-003 | 1-to-1 MCP Server mapping to enterprise systems | Must | Done |
| FR-004 | Hub as central MCP Host orchestrating all connections | Must | Done |

### 3.2 Documentation Requirements

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| FR-005 | Master topology diagram in Mermaid format | Must | Done |
| FR-006 | Component inventory table with subdomains and hosts | Must | Done |
| FR-007 | ADRs for all non-obvious technical decisions | Must | Done |
| FR-008 | Local development startup sequence | Should | Done |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement | Status |
|----|----------|-------------|--------|
| NFR-001 | Observability | All services must be traceable via OpenTelemetry | Specified |
| NFR-002 | Scalability | Architecture must support scale-to-zero | Specified |
| NFR-003 | Portability | Docker-based deployment for all services | Specified |
| NFR-004 | Security | Schema isolation for database access | Specified |

---

## 5. Dependencies

### 5.1 Depends On
- Project constitution principles
- Technology stack decisions

### 5.2 Depended By
- 002-simulated-products (builds the spoke applications)
- 003-mcp-servers (builds the MCP layer)
- 004-agentic-hub (builds the central orchestrator)
- 005-azure-deployment (deploys all components)

---

## 6. Architecture Decision Records (Summary)

| ADR | Decision | Status |
|-----|----------|--------|
| ADR-001 | 1-to-1 MCP Server Per Application | Accepted |
| ADR-002 | Azure Container Apps over Azure Functions | Accepted |
| ADR-003 | Schema-Per-Spoke on Shared PostgreSQL | Accepted |
| ADR-004 | OpenTelemetry → Azure Application Insights | Accepted |
| ADR-005 | FastMCP for MCP Server Implementation | Accepted |
| ADR-006 | Polling (not WebSocket) for Spoke Grids | Accepted |
| ADR-007 | WeasyPrint for PDF Report Generation | Accepted |

---

## 7. Out of Scope

- Actual code implementation (covered in phases 2-4)
- CI/CD pipeline configuration (covered in phase 5)
- Production security hardening
- Load testing and performance optimization

---

## Review & Acceptance Checklist

- [x] All user stories have clear acceptance criteria
- [x] Requirements are testable and measurable
- [x] Dependencies are identified and documented
- [x] Non-functional requirements are specified
- [x] Architecture diagrams are complete
- [x] ADRs are documented and accepted
