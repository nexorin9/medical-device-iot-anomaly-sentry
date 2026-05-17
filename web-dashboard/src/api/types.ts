// Device types
export interface Device {
  mac: string;
  ip: string;
  type: string;
  vendor: string;
  risk_score: number;
  last_seen: string;
  location?: string;
  firmware?: string;
}

// Alert types
export type AlertSeverity = 'low' | 'medium' | 'high' | 'critical';
export type AlertType = 'network_anomaly' | 'traffic_spike' | 'connection_anomaly' | 'statistical_anomaly';

export interface Alert {
  id: number;
  device_mac: string;
  type: AlertType;
  severity: AlertSeverity;
  score: number;
  description: string;
  created_at: string;
  recommendation?: string;
  status?: 'pending' | 'resolved' | 'acknowledged';
}

// Risk score for device detail
export interface RiskScore {
  device_mac: string;
  overall_score: number;
  isolation_forest_score: number;
  statistical_score: number;
  trend: 'increasing' | 'decreasing' | 'stable';
  factors: string[];
}

// Device list response
export interface DeviceListResponse {
  devices: Device[];
  total: number;
}

// Alert list response
export interface AlertListResponse {
  alerts: Alert[];
  total: number;
}

// Device detail response
export interface DeviceDetailResponse {
  device: Device;
  risk_score: RiskScore;
  recent_alerts: Alert[];
}

// Alert detail response
export interface AlertDetailResponse {
  alert: Alert;
  device: Device;
}

// Health check response
export interface HealthResponse {
  status: 'ok' | 'degraded' | 'down';
  version: string;
  uptime: number;
}