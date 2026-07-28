FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/mcp_servers/sap/
COPY ../../shared /app/shared/

ENV PYTHONPATH=/app
ENV MCP_PORT=4001

EXPOSE 4001

CMD ["python", "-m", "mcp_servers.sap.server"]
