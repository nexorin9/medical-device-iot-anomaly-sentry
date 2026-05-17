import React, { useState } from 'react';
import Navbar from './Navbar';
import Sidebar from './Sidebar';

interface LayoutProps {
  children: React.ReactNode;
  activeItem?: string;
  onNavClick?: (id: string) => void;
}

const Layout: React.FC<LayoutProps> = ({ children, activeItem = 'devices', onNavClick }) => {
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const toggleSidebar = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const handleNavClick = (id: string) => {
    if (onNavClick) {
      onNavClick(id);
    }
  };

  return (
    <div className="layout-container">
      <Navbar onMenuClick={toggleSidebar} />
      <div className="layout-body">
        <Sidebar isOpen={sidebarOpen} activeItem={activeItem} onItemClick={handleNavClick} />
        <main className={`layout-main ${sidebarOpen ? '' : 'sidebar-collapsed'}`}>
          {children}
        </main>
      </div>
    </div>
  );
};

export default Layout;