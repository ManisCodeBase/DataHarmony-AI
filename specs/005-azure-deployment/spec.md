# Azure Deployment - Specification

**Feature ID:** 005-azure-deployment  
**Status:** [SPEC]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## 1. Overview

### 1.1 Purpose
Deploy all 14 components (5 frontends, 5 backends, 4 MCP servers) to Azure, configure Cloudflare DNS, and run a complete E2E test suite verifying every CRUD operation and PDF generation flow in the cloud.

### 1.2 Background
Phase 5 transforms the locally-working system into a **fully cloud-hosted production-grade demo**. All components run in Azure with Cloudflare routing, Azure Monitor observability, and scale-to-zero economics.

### 1.3 Goals
- Provision Azure infrastructure via Bicep templates
- Build and push container images to Azure Container Registry
- Deploy all services to Azure Container Apps and Static Web Apps
- Configure Cloudflare DNS routing
- Run comprehensive E2E test suite
- Establish performance baselines

### 1.4 Non-Goals
- MCP Server 1 (Local/Stdio) deployment — remains on developer machine
- Load testing (separate effort)
- Production security hardening beyond baseline

---

## 2. User Stories

### US-005-01: Azure Infrastructure Provisioning
**As a** DevOps engineer  
**I want** automated infrastructure provisioning  
**So that** I can deploy the full environment consistently

#### Acceptance Criteria
- [ ] Bicep templates for all Azure resources
- [ ] Single `az deployment` command provisions everything
- [ ] Key Vault populated with all required secrets
- [ ] Managed identities configured with correct permissions
- [ ] All resources tagged for cost tracking

### US-005-02: Container Deployment
**As a** DevOps engineer  
**I want** containerized services deployed to Azure Container Apps  
**So that** services run with scale-to-zero economics

#### Acceptance Criteria
- [ ] 9 Container Apps deployed (5 APIs + 4 MCP servers)
- [ ] All containers pull from Azure Container Registry
- [ ] Environment variables injected from Key Vault
- [ ] Health probes configured for all apps
- [ ] minReplicas: 0 for scale-to-zero

### US-005-03: Frontend Deployment
**As a** DevOps engineer  
**I want** static frontends deployed to Azure Static Web Apps  
**So that** users can access the UIs via custom domains

#### Acceptance Criteria
- [ ] 5 Static Web Apps deployed
- [ ] Custom domains configured via Cloudflare CNAME
- [ ] API proxy rules routing to Container Apps
- [ ] HTTPS enabled for all domains

### US-005-04: End-to-End Verification
**As a** QA engineer  
**I want** comprehensive E2E tests in the cloud  
**So that** I can verify the entire system works after deployment

#### Acceptance Criteria
- [ ] All health endpoints return OK
- [ ] CRUD operations work for all 4 enterprise systems
- [ ] PDF report generation works end-to-end
- [ ] Write operations reflect in spoke UIs within 3 seconds
- [ ] Traces visible in Application Insights

---

## 3. Functional Requirements

### 3.1 Infrastructure Requirements

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-001 | Resource Group with all resources | Must | rg-mcp-report-hub-prod |
| FR-002 | Container Apps Environment | Must | cae-mcp-hub-prod |
| FR-003 | PostgreSQL Flexible Server | Must | Standard_B1ms |
| FR-004 | Azure OpenAI deployment | Must | GPT-4o |
| FR-005 | Key Vault for secrets | Must | kv-mcp-hub-prod |
| FR-006 | Application Insights | Must | ai-mcp-hub-prod |
| FR-007 | Container Registry | Must | acrmcphubprod |

### 3.2 Deployment Requirements

| ID | Requirement | Priority | Notes |
|----|-------------|----------|-------|
| FR-008 | Docker images for all services | Must | multi-stage builds |
| FR-009 | GitHub Actions workflows | Should | CI/CD automation |
| FR-010 | Database migrations | Must | alembic upgrade head |
| FR-011 | Seed data deployment | Must | all 5 schemas |

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-001 | Cost | Idle cost ≤ $80/month |
| NFR-002 | Availability | 99.5% uptime SLA |
| NFR-003 | Performance | Cold start ≤ 5 seconds |
| NFR-004 | Security | Secrets in Key Vault only |

---

## 5. Dependencies

### 5.1 Depends On
- 001-architecture (infrastructure design)
- 002-simulated-products (services to deploy)
- 003-mcp-servers (MCP servers to deploy)
- 004-agentic-hub (Hub to deploy)

### 5.2 Depended By
- None (final phase)

---

## 6. Azure Resource Summary

| Resource | Name | SKU/Tier |
|----------|------|----------|
| Resource Group | rg-mcp-report-hub-prod | — |
| Container Apps Environment | cae-mcp-hub-prod | Consumption |
| Container Apps (9) | aca-{service}-prod | Consumption |
| Static Web Apps (5) | swa-{app}-prod | Standard |
| Container Registry | acrmcphubprod | Basic |
| PostgreSQL | pg-mcp-hub-prod | Standard_B1ms |
| Azure OpenAI | aoai-mcp-hub-prod | Standard |
| Key Vault | kv-mcp-hub-prod | Standard |
| Application Insights | ai-mcp-hub-prod | — |
| Log Analytics | law-mcp-hub-prod | PerGB2018 |
| Managed Identity (Hub) | mi-hub-prod | — |
| Managed Identity (MCP) | mi-mcp-prod | — |

---

## 7. Cloudflare DNS Configuration

| Subdomain | CNAME Target | Azure Origin |
|-----------|--------------|--------------|
| hub.manibuildsai.com | *.azurestaticapps.net | SWA Hub |
| salesforce.manibuildsai.com | *.azurestaticapps.net | SWA Salesforce |
| sap.manibuildsai.com | *.azurestaticapps.net | SWA SAP |
| workday.manibuildsai.com | *.azurestaticapps.net | SWA Workday |
| jira.manibuildsai.com | *.azurestaticapps.net | SWA Jira |
| mcp-salesforce.manibuildsai.com | *.azurecontainerapps.io | ACA MCP SF |
| mcp-sap.manibuildsai.com | *.azurecontainerapps.io | ACA MCP SAP |
| mcp-workday.manibuildsai.com | *.azurecontainerapps.io | ACA MCP WD |
| mcp-jira.manibuildsai.com | *.azurecontainerapps.io | ACA MCP Jira |

---

## 8. Out of Scope

- MCP Server 1 (Local/Stdio) — developer machine only
- Load testing and performance optimization
- Blue-green or canary deployments
- Multi-region deployment

---

## Review & Acceptance Checklist

- [x] All user stories have clear acceptance criteria
- [x] Requirements are testable and measurable
- [x] Dependencies are identified and documented
- [x] Non-functional requirements are specified
- [x] Azure resources documented
