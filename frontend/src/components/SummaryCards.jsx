import React from 'react';

export default function SummaryCards({ summary }) {
  const total = summary.total_findings || 0;
  const critical = summary.critical || 0;
  const high = summary.high || 0;
  const medium = summary.medium || 0;
  const low = summary.low || 0;

  const cards = [
    { label: 'Total Exposures', count: total, color: '#2563eb', bg: '#eff6ff' },
    { label: 'Critical Severity', count: critical, color: '#dc2626', bg: '#fef2f2' },
    { label: 'High Severity', count: high, color: '#ea580c', bg: '#fff7ed' },
    { label: 'Medium Severity', count: medium, color: '#d97706', bg: '#fffbeb' },
    { label: 'Low Severity', count: low, color: '#64748b', bg: '#f8fafc' },
  ];

  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
      gap: '0.875rem',
      marginBottom: '1.5rem'
    }}>
      {cards.map((c, i) => (
        <div key={i} className="card" style={{
          backgroundColor: '#ffffff',
          border: '1px solid #e2e8f0',
          borderTop: `3px solid ${c.color}`,
          display: 'flex',
          flexDirection: 'column',
          gap: '0.25rem',
          padding: '1rem 1.25rem'
        }}>
          <span style={{ fontSize: '0.75rem', color: '#64748b', fontWeight: '500' }}>
            {c.label}
          </span>
          <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', marginTop: '0.25rem' }}>
            <span style={{ fontSize: '1.75rem', fontWeight: '700', color: '#0f172a', letterSpacing: '-0.02em' }}>
              {c.count}
            </span>
            {total > 0 && i > 0 && (
              <span style={{ fontSize: '0.75rem', fontWeight: '500', color: c.color, backgroundColor: c.bg, padding: '1px 6px', borderRadius: '4px' }}>
                {Math.round((c.count / total) * 100)}%
              </span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
