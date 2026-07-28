# Simulated Enterprise Products - Specification

**Feature ID:** 002-simulated-products  
**Status:** [SPEC]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## 1. Overview

### 1.1 Purpose
Build four independent full-stack enterprise application simulations (Salesforce CRM, SAP ERP, Workday HCM, Jira Ticketing), each with realistic data, a FastAPI backend, a React frontend with live CRUD verification, and its own PostgreSQL schema.

### 1.2 Background
These four applications are the **data sources** for the entire demo. They simulate the back-office systems that exist in most large enterprises. When an agent performs a CRUD operation, the change must be immediately visible in the corresponding application's UI — proving the operation worked without the user having to manually verify in the database.

### 1.3 Goals
- Create 4 realistic enterprise application simulations
- Implement full CRUD REST APIs for each application
- Build React frontends with live data verification grids
- Seed realistic demo data for each system
- Enable OpenTelemetry tracing across all services

### 1.4 Non-Goals
- Real integrations with actual Salesforce/SAP/Workday/Jira APIs
- User authentication (this is a demo system)
- MCP server integration (that's Phase 3)

---

## 2. User Stories

### US-002-01: Salesforce CRM Simulation
**As a** demo presenter  
**I want** a fully functional CRM simulation  
**So that** I can demonstrate account, contact, and opportunity management

#### Acceptance Criteria
- [x] Accounts table with 15+ seeded records
- [x] Contacts linked to accounts with 30+ records
- [x] Opportunities with pipeline stages (25+ records)
- [x] Activities/call logs with 10+ records
- [x] React UI with live grid updating every 3 seconds
- [x] Full CRUD endpoints for all resources
- [x] Create/Edit/Delete UI with form modals and ConfirmDialog

### US-002-02: SAP ERP Simulation
**As a** demo presenter  
**I want** a fully functional ERP simulation  
**So that** I can demonstrate inventory and procurement management

#### Acceptance Criteria
- [x] Materials master table with 20+ items
- [x] Inventory records with quantities per material
- [x] Purchase orders with line items (15+ orders)
- [x] Vendors list with 10+ vendors
- [x] Cost centers for spend tracking
- [x] React UI with live inventory grid
- [x] Create/Edit/Delete UI with form modals and ConfirmDialog

### US-002-03: Workday HCM Simulation
**As a** demo presenter  
**I want** a fully functional HCM simulation  
**So that** I can demonstrate employee and HR management

#### Acceptance Criteria
- [x] Employees table with 20+ records
- [x] Departments (5) with hierarchical structure
- [x] Leave requests with approval workflow (15+ requests)
- [x] Payroll records for each employee (20+ records)
- [x] React UI with employee directory and leave tracker
- [x] Create/Edit/Delete UI with form modals and ConfirmDialog

### US-002-04: Jira Ticketing Simulation
**As a** demo presenter  
**I want** a fully functional ticketing simulation  
**So that** I can demonstrate issue tracking and sprint management

#### Acceptance Criteria
- [x] Projects (3) with different teams
- [x] Issues with status, priority, assignee (30+ issues)
- [x] Sprints with start/end dates (4 sprints)
- [x] Comments on issues (20+ comments)
- [x] React UI with Kanban-style board view
- [x] Create/Edit/Delete UI with form modals and ConfirmDialog
- [x] Kanban cards with hover edit/delete actions

---

## 3. Functional Requirements

### 3.1 Backend Requirements (All Applications)

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-001 | FastAPI REST backend with full CRUD | Must | async endpoints |
| FR-002 | PostgreSQL schema with 4-6 tables | Must | schema isolation |
| FR-003 | Seed data (20-50 records per table) | Must | realistic but fictional |
| FR-004 | Health check endpoint `GET /api/health` | Must | returns `{"status": "ok"}` |
| FR-005 | OpenTelemetry instrumentation | Must | auto-instrumentation |

### 3.2 Frontend Requirements (All Applications)

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-006 | React/TypeScript/Tailwind SPA | Must | consistent stack |
| FR-007 | Live CRUD Verification Grid | Must | 3-second polling |
| FR-008 | Dashboard with stats cards | Should | quick overview |
| FR-009 | Detail panels for records | Should | view/edit forms |
| FR-010 | Branded styling per application | Should | visual distinction |
| FR-011 | Create modal per entity (form dialog) | Must | New button per tab |
| FR-012 | Edit modal per entity (pre-filled form) | Must | Pencil icon per row |
| FR-013 | Delete with confirmation dialog | Must | Trash icon + ConfirmDialog |
| FR-014 | TanStack Query mutations with query invalidation | Must | Real-time grid refresh after write |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-001 | Performance | API response < 200ms for list operations |
| NFR-002 | Observability | All requests traced in Application Insights |
| NFR-003 | Data Integrity | Foreign key constraints enforced |
| NFR-004 | UX | Live indicator visible showing polling status |

---

## 5. Dependencies

### 5.1 Depends On
- 001-architecture (system topology, conventions, shared modules)

### 5.2 Depended By
- 003-mcp-servers (MCP servers call these APIs)
- 005-azure-deployment (deploys these services)

---

## 6. Data Model Summary

### Salesforce Schema
- `accounts` - Companies in CRM
- `contacts` - People linked to accounts
- `opportunities` - Sales deals with stages
- `activities` - Call/meeting logs
- `pipeline_stages` - Reference data for stages

### SAP Schema
- `materials` - Product catalog
- `inventory` - Stock levels per material
- `purchase_orders` - Procurement orders
- `vendors` - Supplier master
- `cost_centers` - Financial organization

### Workday Schema
- `employees` - Employee directory
- `departments` - Organizational units
- `positions` - Job roles
- `leave_requests` - PTO requests
- `payroll_records` - Salary records

### Jira Schema
- `projects` - Project containers
- `issues` - Tickets/tasks
- `sprints` - Time-boxed iterations
- `comments` - Issue discussions
- `attachments` - File references

---

## 7. Out of Scope

- Authentication and authorization
- Real-time WebSocket updates (using polling instead)
- File upload/attachment storage
- Email notifications
- Workflow automation

---

## Review & Acceptance Checklist

- [x] All user stories have clear acceptance criteria
- [x] Requirements are testable and measurable
- [x] Dependencies are identified and documented
- [x] Non-functional requirements are specified
- [ ] Spec reviewed by stakeholders
