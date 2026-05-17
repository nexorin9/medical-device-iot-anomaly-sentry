import React, { useEffect, useState, useMemo } from 'react';
import { getAlerts } from '../api/alerts';
import type { Alert, AlertSeverity } from '../api/types';
import './AlertHistory.css';

const SEVERITY_COLORS: Record<AlertSeverity, string> = {
  low: '#00d4ff',
  medium: '#ffa502',
  high: '#ff6b81',
  critical: '#ff4757'
};

const PAGE_SIZE = 20;

const AlertHistory: React.FC = () => {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filter states
  const [deviceMacFilter, setDeviceMacFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState<string>('');
  const [dateRange, setDateRange] = useState<{ start: string; end: string }>({
    start: '',
    end: ''
  });

  // Pagination
  const [currentPage, setCurrentPage] = useState(1);

  useEffect(() => {
    const fetchAlerts = async () => {
      try {
        const data = await getAlerts({ limit: 500 });
        setAlerts(data);
      } catch (err) {
        setError('告警数据加载失败');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    fetchAlerts();
  }, []);

  // Apply filters
  const filteredAlerts = useMemo(() => {
    return alerts.filter(alert => {
      // Device MAC filter
      if (deviceMacFilter && !alert.device_mac.toLowerCase().includes(deviceMacFilter.toLowerCase())) {
        return false;
      }
      // Severity filter
      if (severityFilter && alert.severity !== severityFilter) {
        return false;
      }
      // Date range filter
      if (dateRange.start) {
        const alertDate = new Date(alert.created_at);
        const startDate = new Date(dateRange.start);
        if (alertDate < startDate) return false;
      }
      if (dateRange.end) {
        const alertDate = new Date(alert.created_at);
        const endDate = new Date(dateRange.end);
        endDate.setHours(23, 59, 59, 999);
        if (alertDate > endDate) return false;
      }
      return true;
    });
  }, [alerts, deviceMacFilter, severityFilter, dateRange]);

  // Pagination calculations
  const totalPages = Math.ceil(filteredAlerts.length / PAGE_SIZE);
  const startIndex = (currentPage - 1) * PAGE_SIZE;
  const endIndex = startIndex + PAGE_SIZE;
  const paginatedAlerts = filteredAlerts.slice(startIndex, endIndex);

  // Reset to page 1 when filters change
  useEffect(() => {
    setCurrentPage(1);
  }, [deviceMacFilter, severityFilter, dateRange]);

  // Export to CSV
  const exportToCSV = () => {
    const headers = ['ID', '设备MAC', '告警类型', '严重程度', '评分', '描述', '时间', '建议'];
    const csvRows = [
      headers.join(','),
      ...filteredAlerts.map(alert => [
        alert.id,
        alert.device_mac,
        alert.type,
        alert.severity,
        alert.score.toFixed(2),
        `"${alert.description.replace(/"/g, '""')}"`,
        alert.created_at,
        `"${(alert.recommendation || '').replace(/"/g, '""')}"`
      ].join(','))
    ];

    const blob = new Blob(['\ufeff' + csvRows.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `alerts_export_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  // Clear filters
  const clearFilters = () => {
    setDeviceMacFilter('');
    setSeverityFilter('');
    setDateRange({ start: '', end: '' });
    setCurrentPage(1);
  };

  if (loading) {
    return (
      <div className="alert-history-loading">
        <div className="loading-spinner"></div>
        <p>正在加载告警数据...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="alert-history-error">
        <p>{error}</p>
      </div>
    );
  }

  return (
    <div className="alert-history">
      <div className="alert-header">
        <h2>告警历史</h2>
        <div className="header-actions">
          <span className="alert-count">共 {filteredAlerts.length} 条告警</span>
          <button className="export-btn" onClick={exportToCSV} disabled={filteredAlerts.length === 0}>
            导出 CSV
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="filters-section">
        <div className="filter-group">
          <label>设备MAC</label>
          <input
            type="text"
            placeholder="输入MAC地址筛选"
            value={deviceMacFilter}
            onChange={e => setDeviceMacFilter(e.target.value)}
          />
        </div>

        <div className="filter-group">
          <label>严重程度</label>
          <select value={severityFilter} onChange={e => setSeverityFilter(e.target.value)}>
            <option value="">全部</option>
            <option value="low">低 (low)</option>
            <option value="medium">中 (medium)</option>
            <option value="high">高 (high)</option>
            <option value="critical">严重 (critical)</option>
          </select>
        </div>

        <div className="filter-group">
          <label>开始日期</label>
          <input
            type="date"
            value={dateRange.start}
            onChange={e => setDateRange(prev => ({ ...prev, start: e.target.value }))}
          />
        </div>

        <div className="filter-group">
          <label>结束日期</label>
          <input
            type="date"
            value={dateRange.end}
            onChange={e => setDateRange(prev => ({ ...prev, end: e.target.value }))}
          />
        </div>

        <button className="clear-btn" onClick={clearFilters}>
          清除筛选
        </button>
      </div>

      {/* Alert Table */}
      <div className="alert-table-container">
        <table className="alert-table">
          <thead>
            <tr>
              <th>时间</th>
              <th>设备MAC</th>
              <th>类型</th>
              <th>严重程度</th>
              <th>评分</th>
              <th>描述</th>
              <th>建议</th>
            </tr>
          </thead>
          <tbody>
            {paginatedAlerts.length === 0 ? (
              <tr>
                <td colSpan={7} className="no-data">暂无告警记录</td>
              </tr>
            ) : (
              paginatedAlerts.map(alert => (
                <tr key={alert.id}>
                  <td className="time-cell">
                    {new Date(alert.created_at).toLocaleString('zh-CN', {
                      year: 'numeric',
                      month: '2-digit',
                      day: '2-digit',
                      hour: '2-digit',
                      minute: '2-digit'
                    })}
                  </td>
                  <td className="mac-cell">{alert.device_mac}</td>
                  <td className="type-cell">{alert.type}</td>
                  <td className="severity-cell">
                    <span
                      className="severity-badge"
                      style={{
                        backgroundColor: `${SEVERITY_COLORS[alert.severity]}20`,
                        color: SEVERITY_COLORS[alert.severity],
                        border: `1px solid ${SEVERITY_COLORS[alert.severity]}`
                      }}
                    >
                      {alert.severity}
                    </span>
                  </td>
                  <td className="score-cell">
                    <span
                      className="score-value"
                      style={{ color: SEVERITY_COLORS[alert.severity] }}
                    >
                      {alert.score.toFixed(2)}
                    </span>
                  </td>
                  <td className="desc-cell" title={alert.description}>
                    {alert.description.length > 50
                      ? `${alert.description.slice(0, 50)}...`
                      : alert.description}
                  </td>
                  <td className="recommendation-cell" title={alert.recommendation || '-'}>
                    {alert.recommendation
                      ? alert.recommendation.length > 30
                        ? `${alert.recommendation.slice(0, 30)}...`
                        : alert.recommendation
                      : '-'}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="pagination">
          <button
            className="page-btn"
            disabled={currentPage === 1}
            onClick={() => setCurrentPage(p => p - 1)}
          >
            上一页
          </button>
          <span className="page-info">
            第 {currentPage} / {totalPages} 页
          </span>
          <button
            className="page-btn"
            disabled={currentPage === totalPages}
            onClick={() => setCurrentPage(p => p + 1)}
          >
            下一页
          </button>
          <span className="page-size-info">
            每页 {PAGE_SIZE} 条
          </span>
        </div>
      )}
    </div>
  );
};

export default AlertHistory;