FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/mcp_servers/jira/
COPY ../../shared /app/shared/

ENV PYTHONPATH=/app
ENV MCP_PORT=4003

EXPOSE 4003

CMD ["python", "-m", "mcp_servers.jira.server"]
