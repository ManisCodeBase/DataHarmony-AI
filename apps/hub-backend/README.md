# Hub Backend

FastAPI backend for the Agentic AI Hub. Orchestrates a tri-agent LangGraph workflow over 5 MCP servers, generates PDF reports, and exposes a real-time SSE API.

## Quick Start

```bash
# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env
# Edit .env with your Azure OpenAI credentials and MCP server URLs

# Run the server
uvicorn main:app --reload --port 8005
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL async connection string | `postgresql+asyncpg://postgres:postgres@localhost:5432/mcp_demo` |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | — |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI API key | — |
| `AZURE_OPENAI_DEPLOYMENT` | Deployment name | `gpt-4o` |
| `SALESFORCE_MCP_URL` | Salesforce MCP SSE URL | `http://localhost:9001/sse` |
| `SAP_MCP_URL` | SAP MCP SSE URL | `http://localhost:9002/sse` |
| `WORKDAY_MCP_URL` | Workday MCP SSE URL | `http://localhost:9003/sse` |
| `JIRA_MCP_URL` | Jira MCP SSE URL | `http://localhost:9004/sse` |
| `REPORTS_DIR` | PDF output directory | `./reports` |
| `ALLOWED_ORIGINS` | CORS origins (comma-separated) | `http://localhost:3000` |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/health` | Hub and MCP server health status |
| `POST` | `/api/chat` | Submit chat message (SSE stream) |
| `GET` | `/api/graph/events` | Subscribe to graph execution events (SSE) |
| `GET` | `/api/reports` | List archived PDF reports |
| `GET` | `/api/reports/{id}/download` | Download a PDF report |
| `GET` | `/api/traces/{trace_id}` | Get node execution log |
| `POST` | `/api/maintenance/cleanup` | Delete expired reports |

## Architecture

```
Request → /api/chat
    → LangGraph StateGraph
        → ingest (classify intent)
        → data_gathering (MCP tool calls)
        → analysis (validation + read-back)
        → report_compiler (Markdown → PDF)
    → SSE events streamed to client
    → PDF archived to hub.report_archive
```

## Running Tests

```bash
pytest tests/ -v
```
