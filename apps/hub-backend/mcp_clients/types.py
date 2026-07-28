"""Health types for the MCP client pool."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ServerHealth:
    connected: bool
    tools: int = 0
    error: Optional[str] = None


@dataclass
class PoolHealth:
    servers: dict[str, ServerHealth] = field(default_factory=dict)
    total_tools_available: int = 0
    total_tools_expected: int = 32

    @property
    def status(self) -> str:
        if not self.servers:
            return "down"
        connected = sum(1 for h in self.servers.values() if h.connected)
        if connected == 0:
            return "down"
        if connected < len(self.servers):
            return "degraded"
        return "ok"
