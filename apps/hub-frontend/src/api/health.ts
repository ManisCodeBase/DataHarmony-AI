import { apiFetch } from './client';
import { HealthResponse } from '../types/api';

export async function fetchHealth(): Promise<HealthResponse> {
  return apiFetch<HealthResponse>('/api/health');
}
