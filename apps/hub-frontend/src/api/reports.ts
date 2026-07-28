import { apiFetch, API_BASE_URL } from './client';
import { ReportListResponse } from '../types/api';

export async function fetchReports(page = 1, limit = 20): Promise<ReportListResponse> {
  return apiFetch<ReportListResponse>(`/api/reports?page=${page}&limit=${limit}`);
}

export function getReportDownloadUrl(reportId: string): string {
  return `${API_BASE_URL}/api/reports/${reportId}/download`;
}
