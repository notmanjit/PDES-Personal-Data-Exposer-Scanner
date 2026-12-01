import React, { useEffect, useState } from 'react';
import { compareScans } from '../api/client';
import RiskBadge from '../components/RiskBadge';

export default function CompareScans({ baseScanId, targetScanId, onBack }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [activeTab, setActiveTab] = useState('new'); // 'new', 'resolved', 'common'

  useEffect(() => {
    if (!baseScanId || !targetScanId) return;
    loadComparison();
  }, [baseScanId, targetScanId]);

  async function loadComparison() {
    setLoading(true);
    try {
      const res = await compareScans(baseScanId, targetScanId);
      setData(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '4rem', color: '#64748b' }}>
        Comparing security findings between scans...
      </div>
    );
  }

  if (error) {
    return (
      <div className="card" style={{ maxWidth: '600px', margin: '3rem auto', textAlign: 'center' }}>
        <h3 style={{ color: '#dc2626', marginBottom: '0.5rem', fontWeight: '600' }}>Comparison Error</h3>
        <p style={{ color: '#64748b' }}>{error}</p>
        <button type="button" className="btn btn-outline" style={{ marginTop: '1rem' }} onClick={onBack}>
          ← Back to History
        </button>
      </div>
    );
  }

  const currentList = activeTab === 'new' ? (data?.new_findings || []) :
                      activeTab === 'resolved' ? (data?.resolved_findings || []) :
                      (data?.common_findings || []);

  return (
    <div style={{ maxWidth: '1280px', margin: '2rem auto', padding: '0 1rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <button type="button" className="btn btn-outline" style={{ marginBottom: '0.75rem', padding: '0.25rem 0.6rem', fontSize: '0.75rem' }} onClick={onBack}>
            ← Back to History
          </button>
          <h2 style={{ fontSize: '1.5rem', fontWeight: '700', color: '#0f172a', letterSpacing: '-0.02em' }}>
            Scan Comparison Audit
          </h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b', marginTop: '0.25rem' }}>
            Base Scan: <span className="font-mono" style={{ color: '#0f172a', fontWeight: '500' }}>{baseScanId.slice(0, 8)}</span> &bull; Target Scan: <span className="font-mono" style={{ color: '#0f172a', fontWeight: '500' }}>{targetScanId.slice(0, 8)}</span>
          </p>
        </div>
      </div>

      {/* Metric comparison tabs */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem', marginBottom: '1.5rem' }}>
        <div
          className="card"
          onClick={() => setActiveTab('new')}
          style={{
            cursor: 'pointer',
            borderLeft: '4px solid #ef4444',
            backgroundColor: activeTab === 'new' ? '#fef2f2' : '#ffffff',
            borderTop: '1px solid #e2e8f0',
            borderRight: '1px solid #e2e8f0',
            borderBottom: '1px solid #e2e8f0',
            transition: 'all 0.15s ease'
          }}
        >
          <span style={{ fontSize: '0.8125rem', color: '#64748b', fontWeight: '500' }}>New Regressions Detected</span>
          <div style={{ fontSize: '1.75rem', fontWeight: '700', color: '#dc2626', marginTop: '0.25rem' }}>
            {data?.new_findings?.length || 0}
          </div>
        </div>

        <div
          className="card"
          onClick={() => setActiveTab('resolved')}
          style={{
            cursor: 'pointer',
            borderLeft: '4px solid #16a34a',
            backgroundColor: activeTab === 'resolved' ? '#f0fdf4' : '#ffffff',
            borderTop: '1px solid #e2e8f0',
            borderRight: '1px solid #e2e8f0',
            borderBottom: '1px solid #e2e8f0',
            transition: 'all 0.15s ease'
          }}
        >
          <span style={{ fontSize: '0.8125rem', color: '#64748b', fontWeight: '500' }}>Resolved / Removed Findings</span>
          <div style={{ fontSize: '1.75rem', fontWeight: '700', color: '#16a34a', marginTop: '0.25rem' }}>
            {data?.resolved_findings?.length || 0}
          </div>
        </div>

        <div
          className="card"
          onClick={() => setActiveTab('common')}
          style={{
            cursor: 'pointer',
            borderLeft: '4px solid #94a3b8',
            backgroundColor: activeTab === 'common' ? '#f8fafc' : '#ffffff',
            borderTop: '1px solid #e2e8f0',
            borderRight: '1px solid #e2e8f0',
            borderBottom: '1px solid #e2e8f0',
            transition: 'all 0.15s ease'
          }}
        >
          <span style={{ fontSize: '0.8125rem', color: '#64748b', fontWeight: '500' }}>Unchanged Exposures</span>
          <div style={{ fontSize: '1.75rem', fontWeight: '700', color: '#334155', marginTop: '0.25rem' }}>
            {data?.common_findings?.length || 0}
          </div>
        </div>
      </div>

      {/* Findings Table */}
      <div className="card" style={{ padding: '0', overflow: 'hidden' }}>
        <div style={{ padding: '1rem 1.25rem', borderBottom: '1px solid #e2e8f0' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: '600', color: '#0f172a', textTransform: 'capitalize' }}>
            {activeTab} Exposures ({currentList.length})
          </h3>
        </div>
        {currentList.length === 0 ? (
          <p style={{ color: '#64748b', padding: '2rem', textAlign: 'center' }}>No items in this category.</p>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.875rem' }}>
            <thead>
              <tr style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#64748b', textAlign: 'left', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                <th style={{ padding: '0.75rem 1rem' }}>Risk</th>
                <th style={{ padding: '0.75rem 1rem' }}>Entity</th>
                <th style={{ padding: '0.75rem 1rem' }}>Masked Value</th>
                <th style={{ padding: '0.75rem 1rem' }}>File & Line</th>
                <th style={{ padding: '0.75rem 1rem' }}>Justification</th>
              </tr>
            </thead>
            <tbody>
              {currentList.map(f => (
                <tr key={f.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '0.75rem 1rem' }}><RiskBadge level={f.risk_level} /></td>
                  <td style={{ padding: '0.75rem 1rem', fontWeight: '500', color: '#0f172a' }}>{f.entity_type}</td>
                  <td className="font-mono" style={{ padding: '0.75rem 1rem', color: '#0f172a', fontSize: '0.8125rem' }}>{f.masked_value}</td>
                  <td className="font-mono" style={{ padding: '0.75rem 1rem', fontSize: '0.75rem', color: '#2563eb' }}>
                    {f.file_path || 'file'}:{f.line_number}
                  </td>
                  <td style={{ padding: '0.75rem 1rem', fontSize: '0.8125rem', color: '#64748b' }}>{f.justification}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
