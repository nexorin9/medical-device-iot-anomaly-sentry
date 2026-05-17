import apiClient from './client';
import type {
  Alert,
  AlertListResponse,
  AlertDetailResponse,
} from './types';

/**
 * Get list of alerts with optional filtering
 */
export async function getAlerts(params?: {
  device_id?: string;
  severity?: string;
  start_time?: string;
  end_time?: string;
  limit?: number;
  offset?: number;
}): Promise<Alert[]> {
  const response = await apiClient.get<AlertListResponse>('/alerts', { params });
  return response.data.alerts;
}

/**
 * Get detailed information for a specific alert
 */
export async function getAlertDetail(id: number): Promise<AlertDetailResponse> {
  const response = await apiClient.get<AlertDetailResponse>(`/alerts/${id}`);
  return response.data;
}

/**
 * Get alert statistics summary
 */
export async function getAlertStats(): Promise<{
  total: number;
  critical: number;
  high: number;
  medium: number;
  low: number;
  last_24h: number;
}> {
  const response = await apiClient.get('/alerts/stats');
  return response.data;
}

/**
 * Get alerts by severity level
 */
export async function getAlertsBySeverity(severity: string): Promise<Alert[]> {
  const response = await apiClient.get<AlertListResponse>('/alerts', {
    params: { severity },
  });
  return response.data.alerts;
}

/**
 * Get recent alerts (last N hours)
 */
export async function getRecentAlerts(hours: number = 24): Promise<Alert[]> {
  const now = new Date();
  const startTime = new Date(now.getTime() - hours * 60 * 60 * 1000).toISOString();
  return getAlerts({ start_time: startTime });
}