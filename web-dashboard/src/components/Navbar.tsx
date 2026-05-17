import React, { useState, useEffect } from 'react';
import { getAlerts } from '../api/alerts';

interface NavbarProps {
  onMenuClick: () => void;
}

const Navbar: React.FC<NavbarProps> = ({ onMenuClick }) => {
  const [alertCount, setAlertCount] = useState(0);
  const [currentTime, setCurrentTime] = useState(new Date());

  useEffect(() => {
    const fetchAlertCount = async () => {
      try {
        const alerts = await getAlerts({ limit: 100 });
        // 计算今日未处理的告警数量
        const today = new Date().toDateString();
        const todayAlerts = Array.isArray(alerts)
          ? alerts.filter(a => new Date(a.created_at).toDateString() === today && a.status !== 'resolved')
          : [];
        setAlertCount(todayAlerts.length);
      } catch (err) {
        console.error('Failed to fetch alert count:', err);
      }
    };

    fetchAlertCount();
    const interval = setInterval(fetchAlertCount, 60000); // 每分钟刷新
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  return (
    <nav className="navbar">
      <div className="navbar-left">
        <button className="menu-toggle" onClick={onMenuClick} aria-label="切换侧边栏">
          <span className="menu-icon">☰</span>
        </button>
        <div className="navbar-brand">
          <span className="brand-icon">🛡️</span>
          <span className="brand-text">医疗设备安全态势感知系统</span>
        </div>
      </div>

      <div className="navbar-center">
        <span className="system-time">
          {currentTime.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
          })}
        </span>
      </div>

      <div className="navbar-right">
        <div className="alert-badge-container">
          <span className="alert-icon">🔔</span>
          {alertCount > 0 && (
            <span className="alert-badge">{alertCount > 99 ? '99+' : alertCount}</span>
          )}
        </div>
        <span className="navbar-status">
          <span className="status-dot online"></span>
          系统正常
        </span>
      </div>
    </nav>
  );
};

export default Navbar;