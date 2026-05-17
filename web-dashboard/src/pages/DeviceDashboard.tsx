import React, { useEffect, useState } from 'react';
import { getDevices } from '../api/devices';
import { getAlerts } from '../api/alerts';
import { Device, Alert } from '../api/types';
import {
  PieChart, Pie, Cell, Tooltip as PieTooltip,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as LineTooltip,
  ResponsiveContainer, Legend
} from 'recharts';
import './DeviceDashboard.css';

const COLORS = {
  low: '#00d4ff',
  medium: '#ffa502',
  high: '#ff6b81',
  critical: '#ff4757'
};

const statusColors = ['#00d4ff', '#7bed9f', '#a55eea'];

const DeviceDashboard: React.FC = () => {
  const [devices, setDevices] = useState<Device[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [devicesRes, alertsRes] = await Promise.all([
          getDevices(),
          getAlerts({ limit: 100 })
        ]);
        setDevices(Array.isArray(devicesRes) ? devicesRes : []);
        setAlerts(Array.isArray(alertsRes) ? alertsRes : []);
      } catch (err) {
        setError('数据加载失败');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  // 计算在线/离线状态（基于 last_seen 距离现在是否 < 5分钟）
  const getOnlineStatus = (lastSeen: string) => {
    const diff = Date.now() - new Date(lastSeen).getTime();
    return diff < 5 * 60 * 1000 ? '在线' : '离线';
  };

  const onlineCount = devices.filter(d => getOnlineStatus(d.last_seen) === '在线').length;
  const offlineCount = devices.length - onlineCount;

  const statusData = [
    { name: '在线', value: onlineCount, color: statusColors[0] },
    { name: '离线', value: offlineCount, color: statusColors[1] }
  ];

  // 设备类型分布
  const deviceTypeCount: Record<string, number> = {};
  devices.forEach(d => {
    deviceTypeCount[d.type] = (deviceTypeCount[d.type] || 0) + 1;
  });
  const typeData = Object.entries(deviceTypeCount).map(([name, value]) => ({ name, value }));

  // 计算每个设备的告警数量
  const alertCountByDevice: Record<string, number> = {};
  alerts.forEach(a => {
    alertCountByDevice[a.device_mac] = (alertCountByDevice[a.device_mac] || 0) + 1;
  });

  // 高风险设备（risk_score >= 0.7）
  const highRiskDevices = devices
    .map(d => ({ ...d, alertCount: alertCountByDevice[d.mac] || 0, online: getOnlineStatus(d.last_seen) }))
    .filter(d => d.risk_score >= 0.7)
    .sort((a, b) => b.risk_score - a.risk_score);

  // 最近7天告警趋势
  const getAlertTrend = () => {
    const now = Date.now();
    const days = ['日', '一', '二', '三', '四', '五', '六'];
    const trend: { day: string; count: number }[] = [];

    for (let i = 6; i >= 0; i--) {
      const date = new Date(now - i * 24 * 60 * 60 * 1000);
      const dayName = `周${days[date.getDay()]}`;
      const count = alerts.filter(a => {
        const alertDate = new Date(a.created_at);
        return alertDate.toDateString() === date.toDateString();
      }).length;
      trend.push({ day: dayName, count });
    }
    return trend;
  };

  const trendData = getAlertTrend();

  // 风险雷达图数据（取前10个设备）
  const radarData = highRiskDevices.slice(0, 10).map(d => ({
    device: d.mac.slice(-8) || d.mac,
    risk: Math.round(d.risk_score * 100),
    alerts: d.alertCount
  }));

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="loading-spinner"></div>
        <p>正在加载设备数据...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="dashboard-error">
        <p>{error}</p>
      </div>
    );
  }

  return (
    <div className="device-dashboard">
      <div className="dashboard-header">
        <h2>设备态势</h2>
        <span className="device-count">共 {devices.length} 台设备</span>
      </div>

      <div className="dashboard-grid">
        {/* 设备卡片 */}
        <div className="devices-grid">
          <h3>设备列表</h3>
          <div className="device-cards">
            {devices.map(device => (
              <div key={device.mac} className={`device-card ${getOnlineStatus(device.last_seen) === '离线' ? 'offline' : ''}`}>
                <div className="device-header">
                  <span className="device-type">{device.type}</span>
                  <span className={`status-badge ${getOnlineStatus(device.last_seen)}`}>
                    {getOnlineStatus(device.last_seen)}
                  </span>
                </div>
                <div className="device-mac">{device.mac}</div>
                <div className="device-info">
                  <span className="device-ip">{device.ip}</span>
                  <span className="device-vendor">{device.vendor}</span>
                </div>
                <div className="device-risk">
                  <div className="risk-label">风险评分</div>
                  <div className="risk-bar">
                    <div
                      className="risk-fill"
                      style={{
                        width: `${device.risk_score * 100}%`,
                        backgroundColor: device.risk_score >= 0.7 ? COLORS.critical :
                                        device.risk_score >= 0.5 ? COLORS.high :
                                        device.risk_score >= 0.3 ? COLORS.medium : COLORS.low
                      }}
                    />
                  </div>
                  <span className="risk-value">{(device.risk_score * 100).toFixed(0)}</span>
                </div>
                <div className="device-alerts">
                  告警: {alertCountByDevice[device.mac] || 0} 条
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 侧边图表 */}
        <div className="dashboard-charts">
          {/* 在线状态饼图 */}
          <div className="chart-card">
            <h4>在线状态</h4>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie
                  data={statusData}
                  cx="50%"
                  cy="50%"
                  innerRadius={40}
                  outerRadius={70}
                  dataKey="value"
                >
                  {statusData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <PieTooltip />
              </PieChart>
            </ResponsiveContainer>
            <div className="chart-legend">
              {statusData.map((entry, index) => (
                <span key={index} className="legend-item">
                  <span className="legend-dot" style={{ background: entry.color }}></span>
                  {entry.name}: {entry.value}
                </span>
              ))}
            </div>
          </div>

          {/* 设备类型分布 */}
          <div className="chart-card">
            <h4>设备类型分布</h4>
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie
                  data={typeData}
                  cx="50%"
                  cy="50%"
                  outerRadius={70}
                  dataKey="value"
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                >
                  {typeData.map((_entry, index) => (
                    <Cell key={`cell-${index}`} fill={statusColors[index % statusColors.length]} />
                  ))}
                </Pie>
                <PieTooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* 风险雷达图 */}
          {radarData.length > 0 && (
            <div className="chart-card">
              <h4>高风险设备雷达</h4>
              <ResponsiveContainer width="100%" height={200}>
                <RadarChart data={radarData}>
                  <PolarGrid />
                  <PolarAngleAxis dataKey="device" tick={{ fill: '#fff', fontSize: 10 }} />
                  <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#fff', fontSize: 10 }} />
                  <Radar name="风险评分" dataKey="risk" stroke="#00d4ff" fill="#00d4ff" fillOpacity={0.5} />
                  <Radar name="告警数" dataKey="alerts" stroke="#ff4757" fill="#ff4757" fillOpacity={0.3} />
                  <Legend />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* 告警趋势 */}
          <div className="chart-card">
            <h4>近7天告警趋势</h4>
            <ResponsiveContainer width="100%" height={180}>
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis dataKey="day" tick={{ fill: '#fff', fontSize: 10 }} />
                <YAxis tick={{ fill: '#fff', fontSize: 10 }} />
                <LineTooltip />
                <Line type="monotone" dataKey="count" stroke="#00d4ff" strokeWidth={2} dot={{ fill: '#00d4ff' }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DeviceDashboard;