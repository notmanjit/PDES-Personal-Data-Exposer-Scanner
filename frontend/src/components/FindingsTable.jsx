import React, { useState } from 'react';
import RiskBadge from './RiskBadge';
import MaskedValue from './MaskedValue';

export default function FindingsTable({ findings, onFilterChange }) {
  const [selectedRisk, setSelectedRisk] = useState('');
  const [selectedEntity, setSelectedEntity] = useState('');
  const [pathFilter, setPathFilter] = useState('');
  const [copiedLoc, setCopiedLoc] = useState(null);

  function handleRiskChange(val) {
    setSelectedRisk(val);
    onFilterChange({ risk_level: val, entity_type: selectedEntity, file_path: pathFilter });
  }

  function handleEntityChange(val) {
    setSelectedEntity(val);
    onFilterChange({ risk_level: selectedRisk, entity_type: val, file_path: pathFilter });
  }

  function handlePathChange(val) {
    setPathFilter(val);
    onFilterChange({ risk_level: selectedRisk, entity_type: selectedEntity, file_path: val });
  }

  function copyLocation(locStr, key) {
    navigator.clipboard.writeText(locStr);
    setCopiedLoc(key);
    setTimeout(() => setCopiedLoc(null), 1500);
  }

  const entityTypes = [
    'email', 'phone', 'credit_card', 'government_id', 'api_key', 'person', 'location', 'organization', 'high_entropy'
  ];

  return (
    <div className="card" style={{ padding: '0', overflow: 'hidden' }}>
      {/* Filtering Header */}
      <div style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: '0.75rem',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '1rem 1.25rem',
        borderBottom: '1px solid #e2e8f0',
        backgroundColor: '#ffffff'
      }}>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.625rem', flex: 1 }}>
          {/* Search File Path */}
          <input
            type="text"
            className="input"
            placeholder="Search by file path..."
            value={pathFilter}
            onChange={(e) => handlePathChange(e.target.value)}
            style={{ maxWidth: '240px' }}
          />

          {/* Risk Level Filter */}
          <select
            className="select"
            value={selectedRisk}
            onChange={(e) => handleRiskChange(e.target.value)}
            style={{ maxWidth: '160px' }}
          >
            <option value="">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>

          {/* Entity Type Filter */}
          <select
            className="select"
            value={selectedEntity}
            onChange={(e) => handleEntityChange(e.target.value)}
            style={{ maxWidth: '180px' }}
          >
            <option value="">All Data Types</option>
            {entityTypes.map(t => (
              <option key={t} value={t}>{t.replace('_', ' ').toUpperCase()}</option>
            ))}
          </select>
        </div>

        <div style={{ fontSize: '0.8125rem', color: '#64748b' }}>
          Showing <strong>{findings.length}</strong> findings
        </div>
      </div>

      {/* Table */}
      {findings.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '3.5rem 1.5rem', color: '#64748b' }}>
          <div style={{
            width: '40px',
            height: '40px',
            borderRadius: '50%',
            backgroundColor: '#dcfce7',
            color: '#16a34a',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            margin: '0 auto 1rem',
            fontSize: '1.25rem'
          }}>
            ✓
          </div>
          <p style={{ fontSize: '1rem', fontWeight: '600', color: '#0f172a', marginBottom: '0.25rem' }}>
            No sensitive data detected
          </p>
          <p style={{ fontSize: '0.8125rem', color: '#64748b' }}>
            Files are clean or no findings matched the active filters.
          </p>
        </div>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.875rem' }}>
            <thead>
              <tr style={{
                backgroundColor: '#f8fafc',
                borderBottom: '1px solid #e2e8f0',
                color: '#475569',
                fontSize: '0.75rem',
                textTransform: 'uppercase',
                letterSpacing: '0.04em'
              }}>
                <th style={{ padding: '0.75rem 1rem' }}>Severity</th>
                <th style={{ padding: '0.75rem 1rem' }}>Type</th>
                <th style={{ padding: '0.75rem 1rem' }}>Source</th>
                <th style={{ padding: '0.75rem 1rem' }}>File & Location</th>
                <th style={{ padding: '0.75rem 1rem' }}>Detected Value</th>
                <th style={{ padding: '0.75rem 1rem' }}>Risk Explanation</th>
              </tr>
            </thead>
            <tbody>
              {findings.map((f, i) => {
                const locKey = `loc-${i}`;
                const locString = `${f.file_path || 'file'}:${f.line_number}`;
                return (
                  <tr
                    key={f.id || i}
                    style={{
                      borderBottom: '1px solid #f1f5f9',
                      backgroundColor: '#ffffff',
                      transition: 'background-color 0.15s ease'
                    }}
                    onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#f8fafc'}
                    onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#ffffff'}
                  >
                    <td style={{ padding: '0.75rem 1rem', whiteSpace: 'nowrap' }}>
                      <RiskBadge level={f.risk_level} />
                    </td>
                    <td style={{ padding: '0.75rem 1rem', fontWeight: '500', color: '#0f172a', whiteSpace: 'nowrap' }}>
                      {f.entity_type.replace('_', ' ').toUpperCase()}
                    </td>
                    <td style={{ padding: '0.75rem 1rem', whiteSpace: 'nowrap' }}>
                      <span style={{
                        fontSize: '0.6875rem',
                        fontWeight: '600',
                        textTransform: 'uppercase',
                        backgroundColor: f.detector_source === 'git_history' ? '#ede9fe' :
                                         f.detector_source === 'both' ? '#eff6ff' : '#f1f5f9',
                        color: f.detector_source === 'git_history' ? '#6d28d9' :
                               f.detector_source === 'both' ? '#1d4ed8' : '#475569',
                        border: f.detector_source === 'git_history' ? '1px solid #ddd6fe' :
                                f.detector_source === 'both' ? '1px solid #bfdbfe' : '1px solid #e2e8f0',
                        padding: '2px 6px',
                        borderRadius: '4px'
                      }}>
                        {f.detector_source.replace('_', ' ')}
                      </span>
                    </td>
                    <td style={{ padding: '0.75rem 1rem' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.375rem' }}>
                        <span className="font-mono" style={{ fontSize: '0.75rem', color: '#0f172a', fontWeight: '500' }}>
                          {f.file_path || 'File'}
                        </span>
                        <button
                          type="button"
                          onClick={() => copyLocation(locString, locKey)}
                          title="Copy file:line"
                          style={{
                            background: 'transparent',
                            border: 'none',
                            cursor: 'pointer',
                            color: copiedLoc === locKey ? '#16a34a' : '#94a3b8',
                            fontSize: '0.6875rem'
                          }}
                        >
                          {copiedLoc === locKey ? '✓' : '⧉'}
                        </button>
                      </div>
                      <div style={{ fontSize: '0.6875rem', color: '#64748b', display: 'flex', gap: '0.5rem', alignItems: 'center', marginTop: '2px' }}>
                        <span>Line {f.line_number}</span>
                        {f.meta_data?.commit_hash && (
                          <span style={{
                            backgroundColor: '#f1f5f9',
                            color: '#475569',
                            border: '1px solid #e2e8f0',
                            padding: '1px 5px',
                            borderRadius: '3px',
                            fontFamily: 'monospace'
                          }}>
                            {f.meta_data.commit_hash}
                          </span>
                        )}
                      </div>
                    </td>
                    <td style={{ padding: '0.75rem 1rem' }}>
                      <MaskedValue findingId={f.id} maskedValue={f.masked_value} />
                    </td>
                    <td style={{ padding: '0.75rem 1rem', fontSize: '0.8125rem', color: '#475569', maxWidth: '340px' }}>
                      {f.justification}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
