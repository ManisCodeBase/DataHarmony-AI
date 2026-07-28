export interface MCPServerStatus {
  connected: boolean;
  tools: number;
  error?: string;
  reconnect_attempt?: number;
}

export interface CheckpointerStatus {
  connected: boolean;
  error?: string;
}

export interface HealthResponse {
  status: 'ok' | 'degraded' | 'down';
  mcp_servers: Record<string, MCPServerStatus>;
  total_tools_available: number;
  total_tools_expected: number;
  checkpointer?: CheckpointerStatus;  // present when HUB_MODE=v6_memory+
}

export interface ReportMetadata {
  system_sources: string[];
  tool_count: number;
  partial_results: boolean;
  warning_messages: string[];
  filename?: string;
}

export interface ReportArchiveItem {
  id: string;
  filename: string;
  intent: string;
  trace_id: string;
  file_size_bytes: number;
  metadata: ReportMetadata;
  created_at: string;
  expires_at: string;
  download_url: string;
}

export interface ReportListResponse {
  reports: ReportArchiveItem[];
  total: number;
  page: number;
  limit: number;
}
