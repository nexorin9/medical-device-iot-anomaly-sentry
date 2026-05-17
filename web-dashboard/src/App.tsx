import React, { useState } from 'react';
import Layout from './components/Layout';
import DeviceDashboard from './pages/DeviceDashboard';
import AlertHistory from './pages/AlertHistory';

type Tab = 'devices' | 'alerts' | 'config';

const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<Tab>('devices');

  const renderContent = () => {
    switch (activeTab) {
      case 'devices':
        return <DeviceDashboard />;
      case 'alerts':
        return <AlertHistory />;
      case 'config':
        return (
          <div className="config-page">
            <h2>系统配置</h2>
            <div className="config-placeholder">
              <p>配置管理功能开发中...</p>
            </div>
          </div>
        );
      default:
        return <DeviceDashboard />;
    }
  };

  const handleNavClick = (id: string) => {
    setActiveTab(id as Tab);
  };

  return (
    <Layout activeItem={activeTab} onNavClick={handleNavClick}>
      {renderContent()}
    </Layout>
  );
};

export default App;