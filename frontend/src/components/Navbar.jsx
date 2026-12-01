import React from 'react';

export default function Navbar({ activeTab, setActiveTab }) {
  const navItems = [
    { id: 'new-scan', label: 'New Scan' },
    { id: 'results', label: 'Dashboard' },
    { id: 'history', label: 'Scan History' },
    { id: 'compare', label: 'Compare Scans' },
    { id: 'admin-rules', label: 'Rules & Patterns' }
  ];

  return (
    <header style={{
      backgroundColor: '#ffffff',
      borderBottom: '1px solid #e2e8f0',
      position: 'sticky',
      top: 0,
      zIndex: 50,
      boxShadow: '0 1px 2px 0 rgba(0, 0, 0, 0.03)'
    }}>
      <div style={{
        maxWidth: '1280px',
        margin: '0 auto',
        padding: '0.75rem 1.5rem',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        {/* Brand */}
        <div
          style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', cursor: 'pointer' }}
          onClick={() => setActiveTab('new-scan')}
        >
          <div style={{
            background: '#2563eb',
            width: '32px',
            height: '32px',
            borderRadius: '6px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: '700',
            fontSize: '1rem',
            color: '#ffffff'
          }}>
            P
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <span style={{ fontSize: '1rem', fontWeight: '700', letterSpacing: '-0.01em', color: '#0f172a' }}>
                PDES
              </span>
              <span style={{
                fontSize: '0.6875rem',
                fontWeight: '600',
                color: '#16a34a',
                backgroundColor: '#dcfce7',
                padding: '1px 6px',
                borderRadius: '4px'
              }}>
                Ready
              </span>
            </div>
            <p style={{ fontSize: '0.75rem', color: '#64748b' }}>Data Exposure Scanner</p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav style={{ display: 'flex', gap: '0.25rem' }}>
          {navItems.map(item => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                style={{
                  background: isActive ? '#f1f5f9' : 'transparent',
                  color: isActive ? '#0f172a' : '#64748b',
                  border: 'none',
                  padding: '0.5rem 0.875rem',
                  borderRadius: '6px',
                  fontWeight: isActive ? '600' : '500',
                  fontSize: '0.875rem',
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                {item.label}
              </button>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
