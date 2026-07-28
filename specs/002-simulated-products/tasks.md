# Simulated Enterprise Products - Task Breakdown

**Feature ID:** 002-simulated-products  
**Spec Reference:** [spec.md](./spec.md)  
**Plan Reference:** [plan.md](./plan.md)  
**Status:** [TASKS]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21 (T005–T020 + full CRUD UI complete)

---

## Task Legend

- `[ ]` - Not started
- `[~]` - In progress
- `[x]` - Completed
- `[P]` - Can run in parallel with adjacent `[P]` tasks

---

## User Story 1: Salesforce CRM Simulation (US-002-01)

### Checkpoint: Salesforce backend and frontend operational

#### T001: Create Salesforce Backend Structure
- **File(s):** `apps/salesforce-backend/`
- **Description:** Set up FastAPI project structure for Salesforce simulation
- **Acceptance:** `uvicorn main:app` starts without errors
- [x] Create directory structure
- [x] Create requirements.txt
- [x] Create main.py with FastAPI app
- [x] Create database.py with async engine
- [x] Add health router

#### T002: Define Salesforce Data Models
- **File(s):** `apps/salesforce-backend/models.py`, `apps/salesforce-backend/schemas.py`
- **Description:** Define SQLAlchemy models and Pydantic schemas
- **Acceptance:** All 5 tables defined with relationships
- [x] Account model and schema
- [x] Contact model and schema
- [x] Opportunity model and schema
- [x] Activity model and schema
- [x] PipelineStage model and schema

#### T003: Implement Salesforce CRUD Routers
- **File(s):** `apps/salesforce-backend/routers/`
- **Description:** Create CRUD endpoints for all resources
- **Acceptance:** All endpoints return correct responses
- [x] accounts.py router
- [x] contacts.py router
- [x] opportunities.py router
- [x] activities.py router

#### T004: Create Salesforce Seed Data
- **File(s):** `shared/db/seed/salesforce_seed.py`
- **Description:** Create realistic seed data
- **Acceptance:** 15 accounts, 30 contacts, 25 opportunities, 10 activities seeded
- [x] Generate account data
- [x] Generate contacts linked to accounts
- [x] Generate opportunities with stages
- [x] Generate activities

#### T005: Build Salesforce Frontend
- **File(s):** `apps/salesforce-frontend/`
- **Description:** Create React frontend with live grid and full CRUD UI
- **Acceptance:** Grid updates within 3 seconds; Create/Edit/Delete works for all 4 entities
- [x] Set up Vite + React + TypeScript
- [x] Create API client (with create/update/delete for all entities)
- [x] Create Dashboard page
- [x] Create LiveGrid component with polling + Actions column (edit/delete)
- [x] Create detail panels
- [x] Create ConfirmDialog component
- [x] Create FormModal + FormField base components
- [x] Create AccountModal, ContactModal, OpportunityModal, ActivityModal
- [x] Wire useMutation + queryClient.invalidateQueries in Dashboard

---

## User Story 2: SAP ERP Simulation (US-002-02)

### Checkpoint: SAP backend and frontend operational

#### T006: Create SAP Backend Structure `[P]`
- **File(s):** `apps/sap-backend/`
- **Description:** Set up FastAPI project structure for SAP simulation
- **Acceptance:** `uvicorn main:app` starts without errors
- [x] Create directory structure
- [x] Create requirements.txt
- [x] Create main.py with FastAPI app
- [x] Create database.py with async engine
- [x] Add health router

#### T007: Define SAP Data Models
- **File(s):** `apps/sap-backend/models.py`, `apps/sap-backend/schemas.py`
- **Description:** Define SQLAlchemy models and Pydantic schemas
- **Acceptance:** All 5 tables defined with relationships
- [x] Material model and schema
- [x] Inventory model and schema
- [x] PurchaseOrder model and schema
- [x] Vendor model and schema
- [x] CostCenter model and schema

#### T008: Implement SAP CRUD Routers
- **File(s):** `apps/sap-backend/routers/`
- **Description:** Create CRUD endpoints for all resources
- **Acceptance:** All endpoints return correct responses
- [x] materials.py router
- [x] inventory.py router
- [x] purchase_orders.py router
- [x] vendors.py router
- [x] cost_centers.py router

#### T009: Create SAP Seed Data
- **File(s):** `shared/db/seed/sap_seed.py`
- **Description:** Create realistic seed data
- **Acceptance:** 20 materials, 20 inventory, 15 POs, 10 vendors seeded
- [x] Generate material data
- [x] Generate inventory records
- [x] Generate purchase orders
- [x] Generate vendor data

#### T010: Build SAP Frontend `[P]`
- **File(s):** `apps/sap-frontend/`
- **Description:** Create React frontend with live grid and full CRUD UI
- **Acceptance:** Grid updates within 3 seconds; Create/Edit/Delete works for all entities
- [x] Set up Vite + React + TypeScript
- [x] Create API client (with create/update/delete for all entities)
- [x] Create Dashboard page
- [x] Create LiveGrid for inventory + Actions column
- [x] Create ConfirmDialog, FormModal, FormField base components
- [x] Create MaterialModal, InventoryModal, PurchaseOrderModal, VendorModal, CostCenterModal
- [x] Wire useMutation + queryClient.invalidateQueries in Dashboard

---

## User Story 3: Workday HCM Simulation (US-002-03)

### Checkpoint: Workday backend and frontend operational

#### T011: Create Workday Backend Structure `[P]`
- **File(s):** `apps/workday-backend/`
- **Description:** Set up FastAPI project structure for Workday simulation
- **Acceptance:** `uvicorn main:app` starts without errors
- [x] Create directory structure
- [x] Create requirements.txt
- [x] Create main.py with FastAPI app
- [x] Create database.py with async engine
- [x] Add health router

#### T012: Define Workday Data Models
- **File(s):** `apps/workday-backend/models.py`, `apps/workday-backend/schemas.py`
- **Description:** Define SQLAlchemy models and Pydantic schemas
- **Acceptance:** All tables defined with relationships
- [x] Employee model and schema
- [x] Department model and schema
- [x] Position model and schema
- [x] LeaveRequest model and schema
- [x] PayrollRecord model and schema

#### T013: Implement Workday CRUD Routers
- **File(s):** `apps/workday-backend/routers/`
- **Description:** Create CRUD endpoints for all resources
- **Acceptance:** All endpoints return correct responses
- [x] employees.py router
- [x] departments.py router
- [x] leave_requests.py router
- [x] payroll.py router

#### T014: Create Workday Seed Data
- **File(s):** `shared/db/seed/workday_seed.py`
- **Description:** Create realistic seed data
- **Acceptance:** 20 employees, 5 departments, 15 leave requests, 20 payroll records
- [x] Generate employee data
- [x] Generate department hierarchy
- [x] Generate leave requests
- [x] Generate payroll records

#### T015: Build Workday Frontend `[P]`
- **File(s):** `apps/workday-frontend/`
- **Description:** Create React frontend with employee directory and full CRUD UI
- **Acceptance:** Grid updates within 3 seconds; Create/Edit/Delete works for all entities
- [x] Set up Vite + React + TypeScript
- [x] Create API client (with create/update/delete for all entities)
- [x] Create Dashboard page
- [x] Create employee directory LiveGrid + Actions column
- [x] Create leave request tracker
- [x] Create ConfirmDialog, FormModal, FormField base components
- [x] Create EmployeeModal, DepartmentModal, LeaveRequestModal, PayrollModal
- [x] Wire useMutation + queryClient.invalidateQueries in Dashboard

---

## User Story 4: Jira Ticketing Simulation (US-002-04)

### Checkpoint: Jira backend and frontend operational

#### T016: Create Jira Backend Structure `[P]`
- **File(s):** `apps/jira-backend/`
- **Description:** Set up FastAPI project structure for Jira simulation
- **Acceptance:** `uvicorn main:app` starts without errors
- [x] Create directory structure
- [x] Create requirements.txt
- [x] Create main.py with FastAPI app
- [x] Create database.py with async engine
- [x] Add health router

#### T017: Define Jira Data Models
- **File(s):** `apps/jira-backend/models.py`, `apps/jira-backend/schemas.py`
- **Description:** Define SQLAlchemy models and Pydantic schemas
- **Acceptance:** All tables defined with relationships
- [x] Project model and schema
- [x] Issue model and schema
- [x] Sprint model and schema
- [x] Comment model and schema

#### T018: Implement Jira CRUD Routers
- **File(s):** `apps/jira-backend/routers/`
- **Description:** Create CRUD endpoints for all resources
- **Acceptance:** All endpoints return correct responses
- [x] projects.py router
- [x] issues.py router
- [x] sprints.py router
- [x] comments.py router

#### T019: Create Jira Seed Data
- **File(s):** `shared/db/seed/jira_seed.py`
- **Description:** Create realistic seed data
- **Acceptance:** 3 projects, 30 issues, 4 sprints, 20 comments seeded
- [x] Generate project data
- [x] Generate issues with various statuses
- [x] Generate sprints
- [x] Generate comments

#### T020: Build Jira Frontend `[P]`
- **File(s):** `apps/jira-frontend/`
- **Description:** Create React frontend with Kanban board and full CRUD UI
- **Acceptance:** Grid updates within 3 seconds; Create/Edit/Delete works for all entities
- [x] Set up Vite + React + TypeScript
- [x] Create API client (with create/update/delete for all entities)
- [x] Create Dashboard page
- [x] Create Kanban board view with hover edit/delete on cards
- [x] Create ConfirmDialog, FormModal, FormField base components
- [x] Create IssueModal, ProjectModal, SprintModal, CommentModal
- [x] Wire useMutation + queryClient.invalidateQueries in Dashboard

---

## Final Integration & Validation

#### T-FINAL-01: Integration Testing
- **Description:** Verify all 4 backends respond to CRUD operations
- **Acceptance:** All health endpoints return OK, CRUD verified
- [x] Test Salesforce API endpoints
- [x] Test SAP API endpoints
- [x] Test Workday API endpoints
- [x] Test Jira API endpoints

#### T-FINAL-02: Live Grid Verification
- **Description:** Verify frontend grids update within 3 seconds
- **Acceptance:** Insert via API, see update in UI < 3s
- [x] Test Salesforce live grid
- [x] Test SAP live grid
- [x] Test Workday live grid
- [x] Test Jira live grid

#### T-FINAL-03: OpenTelemetry Verification
- **Description:** Verify traces appear in Application Insights
- **Acceptance:** At least one E2E trace per application visible
- [ ] Verify trace propagation works
- [ ] Check spans in App Insights

---

## Task Summary

| Status | Count |
|--------|-------|
| Total Tasks | 23 |
| Completed | 22 |
| In Progress | 0 |
| Not Started | 1 |

---

## Execution Wave DAG

```mermaid
flowchart TB
    subgraph Wave1 [Wave 1 - Backend Setup - Parallel]
        T001[SF Backend]
        T006[SAP Backend]
        T011[WD Backend]
        T016[Jira Backend]
    end
    
    subgraph Wave2 [Wave 2 - Models & Routers]
        T002[SF Models]
        T003[SF Routers]
        T007[SAP Models]
        T008[SAP Routers]
        T012[WD Models]
        T013[WD Routers]
        T017[Jira Models]
        T018[Jira Routers]
    end
    
    subgraph Wave3 [Wave 3 - Seed & Frontend - Parallel]
        T004[SF Seed]
        T005[SF Frontend]
        T009[SAP Seed]
        T010[SAP Frontend]
        T014[WD Seed]
        T015[WD Frontend]
        T019[Jira Seed]
        T020[Jira Frontend]
    end
    
    subgraph Wave4 [Wave 4 - Validation]
        TF1[Integration]
        TF2[Live Grid]
        TF3[OTel]
    end
    
    T001 --> T002 --> T003 --> T004 --> TF1
    T001 --> T005
    T006 --> T007 --> T008 --> T009 --> TF1
    T006 --> T010
    T011 --> T012 --> T013 --> T014 --> TF1
    T011 --> T015
    T016 --> T017 --> T018 --> T019 --> TF1
    T016 --> T020
    T005 --> TF2
    T010 --> TF2
    T015 --> TF2
    T020 --> TF2
    TF1 --> TF3
    TF2 --> TF3
```

---

## Notes

- All 4 applications can be developed in parallel
- Each application is independent and can be tested in isolation
- Frontends can be started once backends have health endpoints working
