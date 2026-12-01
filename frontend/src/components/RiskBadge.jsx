import React from 'react';

export default function RiskBadge({ level }) {
  const norm = (level || 'Low').toLowerCase();

  let badgeStyle = 'badge-low';
  if (norm === 'critical') badgeStyle = 'badge-critical';
  else if (norm === 'high') badgeStyle = 'badge-high';
  else if (norm === 'medium') badgeStyle = 'badge-medium';

  return (
    <span style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: '0.375rem',
      padding: '0.15rem 0.5rem',
      borderRadius: '4px',
      fontSize: '0.75rem',
      fontWeight: '600',
      letterSpacing: '0.02em'
    }} className={badgeStyle}>
      <span style={{
        width: '6px',
        height: '6px',
        borderRadius: '50%',
        backgroundColor: 'currentColor'
      }} />
      {level || 'Low'}
    </span>
  );
}
