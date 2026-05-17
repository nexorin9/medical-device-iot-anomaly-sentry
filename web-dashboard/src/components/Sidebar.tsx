import React from 'react';

type NavItem = {
  id: string;
  label: string;
  icon: string;
  path: string;
};

const navItems: NavItem[] = [
  { id: 'devices', label: '设备态势', icon: '📊', path: '/devices' },
  { id: 'alerts', label: '告警历史', icon: '🔔', path: '/alerts' },
  { id: 'config', label: '系统配置', icon: '⚙️', path: '/config' },
];

interface SidebarProps {
  isOpen: boolean;
  activeItem?: string;
  onItemClick?: (id: string) => void;
}

const Sidebar: React.FC<SidebarProps> = ({ isOpen, activeItem = 'devices', onItemClick }) => {
  const handleClick = (id: string) => {
    if (onItemClick) {
      onItemClick(id);
    }
  };

  return (
    <aside className={`sidebar ${isOpen ? 'open' : 'collapsed'}`}>
      <div className="sidebar-header">
        <span className="sidebar-title">{isOpen ? '导航菜单' : '菜单'}</span>
      </div>
      <nav className="sidebar-nav">
        {navItems.map(item => (
          <button
            key={item.id}
            className={`nav-item ${activeItem === item.id ? 'active' : ''}`}
            onClick={() => handleClick(item.id)}
            title={item.label}
          >
            <span className="nav-icon">{item.icon}</span>
            {isOpen && <span className="nav-label">{item.label}</span>}
          </button>
        ))}
      </nav>
      <div className="sidebar-footer">
        <div className="system-info">
          <span className="version">v1.0.0</span>
          {isOpen && <span className="copyright">医疗设备安全监测</span>}
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;