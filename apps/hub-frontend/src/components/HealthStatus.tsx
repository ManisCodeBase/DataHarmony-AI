import { useQuery } from '@tanstack/react-query';
import { Database } from 'lucide-react';
import { fetchHealth } from '../api/health';

function Dot({ connected, pulse = false }: Readonly<{ connected: boolean; pulse?: boolean }>) {
  return (
    <span
      className={`inline-block w-2 h-2 rounded-full flex-shrink-0 ${
        connected
          ? `bg-green-500${pulse ? ' animate-pulse' : ''}`
          : 'bg-red-500'
      }`}
    />
  );
}

export function HealthStatus() {
  const { data, isError } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 3_000,
  });

  if (isError || !data) {
    return (
      <div className="flex items-center gap-1.5 text-xs text-red-400">
        <Dot connected={false} />
        <span>Hub offline</span>
      </div>
    );
  }

  const allOk = data.status === 'ok';
  const statusColor = data.status === 'ok' ? 'text-green-400'
    : data.status === 'degraded' ? 'text-yellow-400'
    : 'text-red-400';

  return (
    <div className="flex items-center gap-4 text-xs">
      {/* Overall status */}
      <div className="flex items-center gap-1.5">
        <Dot connected={allOk} pulse={allOk} />
        <span className={`font-medium ${statusColor}`}>{data.status.toUpperCase()}</span>
      </div>

      {/* MCP server dots */}
      <div className="hidden sm:flex items-center gap-2">
        {Object.entries(data.mcp_servers).map(([name, server]) => (
          <div key={name} className="flex items-center gap-1" title={`${name}: ${server.error ?? `${server.tools} tools`}`}>
            <Dot connected={server.connected} />
            <span className="text-gray-400 capitalize">{name}</span>
          </div>
        ))}
      </div>

      {/* Tool count */}
      <span className={`font-mono tabular-nums ${
        data.total_tools_available === data.total_tools_expected
          ? 'text-green-500' : 'text-yellow-400'
      }`}>
        {data.total_tools_available}/{data.total_tools_expected}
      </span>

      {/* Checkpointer (v6 modes) */}
      {data.checkpointer && (
        <div
          className="flex items-center gap-1"
          title={data.checkpointer.connected ? 'PostgreSQL checkpointer connected' : (data.checkpointer.error ?? 'Checkpointer disconnected')}
        >
          <Database className={`w-3 h-3 ${data.checkpointer.connected ? 'text-blue-400' : 'text-red-400'}`} />
          <span className={data.checkpointer.connected ? 'text-blue-400' : 'text-red-400'}>
            {data.checkpointer.connected ? 'Memory' : 'No memory'}
          </span>
        </div>
      )}
    </div>
  );
}
