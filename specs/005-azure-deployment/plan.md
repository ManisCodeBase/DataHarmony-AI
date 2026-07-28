# Azure Deployment - Technical Plan

**Feature ID:** 005-azure-deployment  
**Spec Reference:** [spec.md](./spec.md)  
**Status:** [PLAN]  
**Created:** 2026-06-20  
**Updated:** 2026-06-21

---

## 1. Constitution Compliance Check

- [x] Architecture principles followed (all infrastructure as code)
- [x] Code quality standards will be met (Bicep modules, GitHub Actions)
- [x] Testing requirements understood (E2E tests in cloud environment)
- [x] Observability standards included (App Insights configured)
- [x] Security constraints addressed (Key Vault for all secrets)

---

## 2. Technical Overview

### 2.1 Solution Summary
Deploy all services to Azure using Bicep for infrastructure, Azure Container Registry for images, Azure Container Apps for backends/MCP servers, and Azure Static Web Apps for frontends. Configure Cloudflare for DNS routing.

### 2.2 Architecture Diagram

```mermaid
flowchart TB
    subgraph Cloudflare [Cloudflare DNS]
        cf[manibuildsai.com]
    end
    
    subgraph Azure [Azure Subscription]
        subgraph RG [Resource Group]
            subgraph SWA [Static Web Apps]
                swa1[Hub]
                swa2[Salesforce]
                swa3[SAP]
                swa4[Workday]
                swa5[Jira]
            end
            
            subgraph CAE [Container Apps Environment]
                aca1[Hub API]
                aca2[SF API]
                aca3[SAP API]
                aca4[WD API]
                aca5[Jira API]
                aca6[MCP SF]
                aca7[MCP SAP]
                aca8[MCP WD]
                aca9[MCP Jira]
            end
            
            subgraph Data [Data Services]
                pg[(PostgreSQL)]
                aoai[Azure OpenAI]
                kv[Key Vault]
                ai[App Insights]
            end
            
            acr[Container Registry]
        end
    end
    
    cf --> swa1
    cf --> swa2
    cf --> swa3
    cf --> swa4
    cf --> swa5
    cf --> aca6
    cf --> aca7
    cf --> aca8
    cf --> aca9
    
    swa1 --> aca1
    swa2 --> aca2
    swa3 --> aca3
    swa4 --> aca4
    swa5 --> aca5
    
    aca1 --> aca6
    aca1 --> aca7
    aca1 --> aca8
    aca1 --> aca9
    aca1 --> aoai
    
    aca2 --> pg
    aca3 --> pg
    aca4 --> pg
    aca5 --> pg
    aca1 --> pg
    
    aca1 --> kv
    aca2 --> kv
    
    acr --> CAE
```

---

## 3. Bicep Module Structure

```
infra/bicep/
├── main.bicep              ← Orchestrator
├── parameters/
│   ├── prod.json
│   └── dev.json
└── modules/
    ├── container-registry.bicep
    ├── container-apps-env.bicep
    ├── container-app.bicep
    ├── static-web-app.bicep
    ├── postgresql.bicep
    ├── key-vault.bicep
    ├── app-insights.bicep
    ├── managed-identity.bicep
    └── azure-openai.bicep
```

---

## 4. Deployment Order

```mermaid
flowchart LR
    subgraph Phase1 [Phase 1: Foundation]
        p1[Resource Group]
        p2[Log Analytics]
        p3[App Insights]
        p4[Key Vault]
        p5[Container Registry]
        p6[PostgreSQL]
    end
    
    subgraph Phase2 [Phase 2: Secrets]
        s1[Set KV Secrets]
        s2[DB Migrations]
        s3[Seed Data]
    end
    
    subgraph Phase3 [Phase 3: Compute]
        c1[Build Images]
        c2[Push to ACR]
        c3[Deploy CAE]
        c4[Deploy Container Apps]
    end
    
    subgraph Phase4 [Phase 4: Frontend]
        f1[Deploy Static Web Apps]
        f2[Configure Cloudflare]
    end
    
    subgraph Phase5 [Phase 5: Verify]
        v1[Run E2E Tests]
    end
    
    p1 --> p2 --> p3
    p1 --> p4
    p1 --> p5
    p1 --> p6
    p3 --> s1
    p4 --> s1
    p6 --> s2 --> s3
    p5 --> c1 --> c2
    s1 --> c3
    c2 --> c4
    c3 --> c4
    c4 --> f1 --> f2 --> v1
```

---

## 5. Container App Configuration

| App | Image | Port | Scale | Env Vars |
|-----|-------|------|-------|----------|
| aca-hub-api | hub-api:latest | 8000 | 0-3 | AOAI_*, DB_*, MCP_* |
| aca-salesforce-api | salesforce-api:latest | 8000 | 0-2 | DB_*, AI_* |
| aca-sap-api | sap-api:latest | 8000 | 0-2 | DB_*, AI_* |
| aca-workday-api | workday-api:latest | 8000 | 0-2 | DB_*, AI_* |
| aca-jira-api | jira-api:latest | 8000 | 0-2 | DB_*, AI_* |
| aca-mcp-salesforce | mcp-salesforce:latest | 8080 | 0-2 | SF_API_URL |
| aca-mcp-sap | mcp-sap:latest | 8080 | 0-2 | SAP_API_URL |
| aca-mcp-workday | mcp-workday:latest | 8080 | 0-2 | WD_API_URL |
| aca-mcp-jira | mcp-jira:latest | 8080 | 0-2 | JIRA_API_URL |

---

## 6. Key Vault Secrets

| Secret Name | Description |
|-------------|-------------|
| azure-openai-key | Azure OpenAI API key |
| azure-openai-endpoint | Azure OpenAI endpoint |
| db-connection-string | PostgreSQL connection string |
| appinsights-connection-string | App Insights connection |
| acr-username | Container Registry username |
| acr-password | Container Registry password |

---

## 7. E2E Test Scenarios

| Scenario | Endpoint | Expected Result |
|----------|----------|-----------------|
| Hub Health | GET /api/health | MCP connections: 4 true, 1 false |
| Salesforce CRUD | POST /api/accounts | 201 Created |
| SAP Inventory | GET /api/inventory | 200 with items |
| Workday Employee | GET /api/employees | 200 with 20+ records |
| Jira Issue | POST /api/issues | 201 Created |
| PDF Report | POST /api/chat (read) | PDF download URL |
| Write Propagation | Create → Check UI | < 3 seconds |
| Full Trace | Any operation | Visible in App Insights |

---

## 8. Cost Estimation

| Resource | Monthly Cost (Idle) | Monthly Cost (Active) |
|----------|--------------------|-----------------------|
| Container Apps (9) | $0 | ~$50 |
| PostgreSQL B1ms | $12 | $12 |
| Static Web Apps (5) | $45 | $45 |
| Key Vault | $1 | $1 |
| App Insights | $2 | $10 |
| Container Registry | $5 | $5 |
| Azure OpenAI | $0 | ~$50 |
| **Total** | **~$65** | **~$173** |

---

## Plan Review Checklist

- [x] Plan aligns with project constitution
- [x] All spec requirements are addressed
- [x] Architecture is documented
- [x] Deployment order defined
- [x] E2E test scenarios listed
- [x] Cost estimation provided
