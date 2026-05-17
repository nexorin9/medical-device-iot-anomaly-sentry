import apiClient from './client';
import type {
  Device,
  DeviceListResponse,
  DeviceDetailResponse,
  RiskScore,
} from './types';

/**
 * Get list of all devices with optional filtering
 */
export async function getDevices(): Promise<Device[]> {
  const response = await apiClient.get<DeviceListResponse>('/devices');
  return response.data.devices;
}

/**
 * Get detailed information for a specific device
 */
export async function getDeviceDetail(mac: string): Promise<DeviceDetailResponse> {
  const response = await apiClient.get<DeviceDetailResponse>(`/devices/${mac}`);
  return response.data;
}

/**
 * Get risk score for a specific device
 */
export async function getDeviceRiskScore(mac: string): Promise<RiskScore> {
  const response = await apiClient.get<RiskScore>(`/devices/${mac}/risk`);
  return response.data;
}

/**
 * Get devices by risk level
 */
export async function getDevicesByRisk(minScore: number): Promise<Device[]> {
  const response = await apiClient.get<DeviceListResponse>('/devices', {
    params: { min_risk_score: minScore },
  });
  return response.data.devices;
}

/**
 * Get device statistics summary
 */
export async function getDeviceStats(): Promise<{
  total: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
  online: number;
}> {
  const response = await apiClient.get('/devices/stats');
  return response.data;
}