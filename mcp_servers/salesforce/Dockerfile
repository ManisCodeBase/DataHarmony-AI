FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy MCP server code
COPY . /app/mcp_servers/salesforce/

# Copy shared module
COPY ../../shared /app/shared/

ENV PYTHONPATH=/app
ENV MCP_PORT=4000

EXPOSE 4000

CMD ["python", "-m", "mcp_servers.salesforce.server"]
