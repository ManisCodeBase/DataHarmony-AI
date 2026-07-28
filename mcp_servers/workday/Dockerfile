FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/mcp_servers/workday/
COPY ../../shared /app/shared/

ENV PYTHONPATH=/app
ENV MCP_PORT=4002

EXPOSE 4002

CMD ["python", "-m", "mcp_servers.workday.server"]
