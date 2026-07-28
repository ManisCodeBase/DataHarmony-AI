# Azure Deployment - Task Breakdown

**Feature ID:** 005-azure-deployment  
**Spec Reference:** [spec.md](./spec.md)  
**Plan Reference:** [plan.md](./plan.md)  
**Status:** [TASKS]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## Task Legend

- `[ ]` - Not started
- `[~]` - In progress
- `[x]` - Completed
- `[P]` - Can run in parallel with adjacent `[P]` tasks

---

## User Story 1: Azure Infrastructure Provisioning (US-005-01)

### Checkpoint: All Azure resources provisioned via Bicep

#### T001: Create Bicep Module Structure
- **File(s):** `infra/bicep/`
- **Description:** Set up Bicep project with modules
- **Acceptance:** Directory structure created with main.bicep
- [ ] Create directory structure
- [ ] Create main.bicep orchestrator
- [ ] Create parameters/prod.json
- [ ] Create parameters/dev.json

#### T002: Create Core Infrastructure Modules `[P]`
- **File(s):** `infra/bicep/modules/`
- **Description:** Create Bicep modules for core resources
- **Acceptance:** Modules deploy without errors
- [ ] container-registry.bicep
- [ ] key-vault.bicep
- [ ] app-insights.bicep (with Log Analytics)
- [ ] managed-identity.bicep

#### T003: Create Data Tier Modules `[P]`
- **File(s):** `infra/bicep/modules/`
- **Description:** Create Bicep modules for data services
- **Acceptance:** PostgreSQL and OpenAI deploy correctly
- [ ] postgresql.bicep
- [ ] azure-openai.bicep

#### T004: Create Compute Modules
- **File(s):** `infra/bicep/modules/`
- **Description:** Create Bicep modules for compute
- **Acceptance:** Container Apps Environment and apps deploy
- [ ] container-apps-env.bicep
- [ ] container-app.bicep (parameterized)
- [ ] static-web-app.bicep

#### T005: Test Infrastructure Deployment
- **File(s):** `infra/bicep/main.bicep`
- **Description:** Deploy to dev environment and validate
- **Acceptance:** All resources created, health checks pass
- [ ] Deploy to dev subscription
- [ ] Verify resource creation
- [ ] Test Key Vault access

---

## User Story 2: Container Deployment (US-005-02)

### Checkpoint: All 9 Container Apps running in Azure

#### T006: Create Dockerfiles for All Services
- **File(s):** `apps/*/Dockerfile`, `mcp_servers/*/Dockerfile`
- **Description:** Create production Dockerfiles
- **Acceptance:** All images build successfully
- [ ] Hub backend Dockerfile
- [ ] Salesforce backend Dockerfile
- [ ] SAP backend Dockerfile
- [ ] Workday backend Dockerfile
- [ ] Jira backend Dockerfile
- [ ] MCP Salesforce Dockerfile
- [ ] MCP SAP Dockerfile
- [ ] MCP Workday Dockerfile
- [ ] MCP Jira Dockerfile

#### T007: Create Docker Compose for Local Testing
- **File(s):** `docker-compose.yml`
- **Description:** Test all containers locally
- **Acceptance:** All services start and communicate
- [ ] Create docker-compose.yml
- [ ] Test service communication
- [ ] Verify health endpoints

#### T008: Build and Push Images
- **Description:** Build and push all images to ACR
- **Acceptance:** All 9 images in ACR with :latest tag
- [ ] Build all images
- [ ] Tag with ACR prefix
- [ ] Push to ACR
- [ ] Verify in Azure Portal

#### T009: Deploy Container Apps
- **Description:** Deploy all 9 Container Apps
- **Acceptance:** All apps Running state in Azure Portal
- [ ] Deploy Hub API
- [ ] Deploy 4 Spoke APIs
- [ ] Deploy 4 MCP Servers
- [ ] Configure environment variables from Key Vault

---

## User Story 3: Frontend Deployment (US-005-03)

### Checkpoint: All 5 frontends accessible via custom domains

#### T010: Create Static Web App Configs
- **File(s):** `apps/*/staticwebapp.config.json`
- **Description:** Configure routing rules for each frontend
- **Acceptance:** API routes proxy correctly to Container Apps
- [ ] Hub staticwebapp.config.json
- [ ] Salesforce staticwebapp.config.json
- [ ] SAP staticwebapp.config.json
- [ ] Workday staticwebapp.config.json
- [ ] Jira staticwebapp.config.json

#### T011: Create GitHub Actions Workflows
- **File(s):** `.github/workflows/`
- **Description:** CI/CD for Static Web Apps
- **Acceptance:** Push to main triggers deployment
- [ ] deploy-hub-frontend.yml
- [ ] deploy-salesforce-frontend.yml
- [ ] deploy-sap-frontend.yml
- [ ] deploy-workday-frontend.yml
- [ ] deploy-jira-frontend.yml

#### T012: Deploy Static Web Apps
- **Description:** Deploy all 5 frontends
- **Acceptance:** All SWAs accessible via default URLs
- [ ] Deploy Hub frontend
- [ ] Deploy Salesforce frontend
- [ ] Deploy SAP frontend
- [ ] Deploy Workday frontend
- [ ] Deploy Jira frontend

#### T013: Configure Cloudflare DNS
- **File(s):** `infra/cloudflare/dns-records.md`
- **Description:** Set up CNAME records for custom domains
- **Acceptance:** All subdomains resolve to Azure
- [ ] Configure hub.manibuildsai.com
- [ ] Configure salesforce.manibuildsai.com
- [ ] Configure sap.manibuildsai.com
- [ ] Configure workday.manibuildsai.com
- [ ] Configure jira.manibuildsai.com
- [ ] Configure mcp-*.manibuildsai.com (4 records)
- [ ] Verify SSL certificates

---

## User Story 4: End-to-End Verification (US-005-04)

### Checkpoint: All E2E tests pass in cloud environment

#### T014: Run Database Migrations
- **Description:** Apply migrations to Azure PostgreSQL
- **Acceptance:** All 5 schemas created
- [ ] Connect to Azure PostgreSQL
- [ ] Run alembic upgrade head for all schemas
- [ ] Verify tables created

#### T015: Seed Production Data
- **Description:** Run seed scripts for all schemas
- **Acceptance:** Expected record counts in each table
- [ ] Seed salesforce schema
- [ ] Seed sap schema
- [ ] Seed workday schema
- [ ] Seed jira schema
- [ ] Seed hub schema

#### T016: Verify Health Endpoints
- **Description:** Check all services respond OK
- **Acceptance:** All health endpoints return 200
- [ ] Test Hub API health
- [ ] Test 4 Spoke API health endpoints
- [ ] Test 4 MCP Server health endpoints

#### T017: Run CRUD Verification Tests
- **Description:** Execute CRUD operations on all systems
- **Acceptance:** All operations succeed
- [ ] Salesforce CRUD test
- [ ] SAP CRUD test
- [ ] Workday CRUD test
- [ ] Jira CRUD test

#### T018: Run PDF Report Test
- **Description:** Generate PDF report via Hub
- **Acceptance:** PDF downloads with correct data
- [ ] Submit read report prompt to Hub
- [ ] Verify PDF generated
- [ ] Download and validate content

#### T019: Verify Trace Propagation
- **Description:** Check traces in Application Insights
- **Acceptance:** Full distributed trace visible
- [ ] Execute operation through Hub
- [ ] Find trace in App Insights
- [ ] Verify all hops present (Hub → MCP → API → DB)

---

## Final Integration & Validation

#### T-FINAL-01: Performance Baseline
- **Description:** Measure cold start and response times
- **Acceptance:** Cold start ≤ 5s, API response ≤ 500ms
- [ ] Measure Container App cold starts
- [ ] Measure API response times
- [ ] Document baseline metrics

#### T-FINAL-02: Create Deployment Documentation
- **File(s):** `docs/DEPLOYMENT.md`
- **Description:** Document deployment process
- **Acceptance:** New developer can deploy from docs
- [ ] Document prerequisites
- [ ] Document step-by-step process
- [ ] Add troubleshooting section

---

## Task Summary

| Status | Count |
|--------|-------|
| Total Tasks | 21 |
| Completed | 0 |
| In Progress | 0 |
| Not Started | 21 |

---

## Execution Wave DAG

```mermaid
flowchart TB
    subgraph Wave1 [Wave 1 - Bicep Setup]
        T001[Module Structure]
        T002[Core Modules]
        T003[Data Modules]
    end
    
    subgraph Wave2 [Wave 2 - Infrastructure]
        T004[Compute Modules]
        T005[Test Deploy]
    end
    
    subgraph Wave3 [Wave 3 - Containers]
        T006[Dockerfiles]
        T007[Compose Test]
        T008[Build/Push]
        T009[Deploy Apps]
    end
    
    subgraph Wave4 [Wave 4 - Frontends]
        T010[SWA Configs]
        T011[GH Actions]
        T012[Deploy SWAs]
        T013[Cloudflare]
    end
    
    subgraph Wave5 [Wave 5 - Data]
        T014[Migrations]
        T015[Seed Data]
    end
    
    subgraph Wave6 [Wave 6 - Verification]
        T016[Health]
        T017[CRUD]
        T018[PDF]
        T019[Traces]
        TF1[Performance]
        TF2[Documentation]
    end
    
    T001 --> T002 --> T004
    T001 --> T003 --> T004
    T004 --> T005
    T005 --> T006 --> T007 --> T008 --> T009
    T005 --> T010 --> T011 --> T012 --> T013
    T005 --> T014 --> T015
    T009 --> T016
    T013 --> T016
    T015 --> T16
    T016 --> T017 --> T018 --> T019
    T019 --> TF1 --> TF2
```

---

## Notes

- Infrastructure must be deployed before containers
- Database migrations required before seeding
- E2E tests should run after all services healthy
- Document any manual steps for future reference
