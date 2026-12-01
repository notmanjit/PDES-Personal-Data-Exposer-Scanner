import React, { useEffect, useState } from 'react';
import { listScans } from '../api/client';

export default function History({ onSelectScan, onCompare }) {
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedForCompare, setSelectedForCompare] = useState([]);

  useEffect(() => {
    loadScans();
  }, []);

  async function loadScans() {
    setLoading(true);
    try {
      const data = await listScans(50);
      setScans(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function toggleCompareSelection(scanId) {
    if (selectedForCompare.includes(scanId)) {
      setSelectedForCompare(selectedForCompare.filter(id => id !== scanId));
    } else {
      if (selectedForCompare.length >= 2) {
        setSelectedForCompare([selectedForCompare[1], scanId]);
      } else {
        setSelectedForCompare([...selectedForCompare, scanId]);
      }
    }
  }

  return (
    <div style={{ maxWidth: '1280px', margin: '2rem auto', padding: '0 1rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: '700', color: '#0f172a', letterSpacing: '-0.02em' }}>
            Historical Scans Log
          </h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Audit and track security posture across repositories and directories over time.
          </p>
        </div>

        {selectedForCompare.length === 2 && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onCompare(selectedForCompare[0], selectedForCompare[1])}
          >
            Compare 2 Selected Scans →
          </button>
        )}
      </div>

      {error && (
        <div style={{ backgroundColor: '#fef2f2', border: '1px solid #fecaca', color: '#991b1b', padding: '0.75rem 1rem', borderRadius: '8px', marginBottom: '1.5rem', fontSize: '0.875rem' }}>
          {error}
        </div>
      )}

      {loading ? (
        <div style={{ textAlign: 'center', padding: '3rem', color: '#64748b' }}>Loading scan history...</div>
      ) : scans.length === 0 ? (
        <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
          <p style={{ color: '#64748b', fontSize: '1rem', marginBottom: '1rem' }}>No scan history recorded yet.</p>
        </div>
      ) : (
        <div className="card" style={{ padding: '0', overflowX: 'auto', border: '1px solid #e2e8f0', borderRadius: '8px' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.875rem' }}>
            <thead>
              <tr style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#64748b', textAlign: 'left', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                <th style={{ padding: '0.75rem 1rem', width: '40px' }}>Select</th>
                <th style={{ padding: '0.75rem 1rem' }}>Target</th>
                <th style={{ padding: '0.75rem 1rem' }}>Type</th>
                <th style={{ padding: '0.75rem 1rem' }}>Status</th>
                <th style={{ padding: '0.75rem 1rem' }}>Files</th>
                <th style={{ padding: '0.75rem 1rem' }}>Findings</th>
                <th style={{ padding: '0.75rem 1rem' }}>Date</th>
                <th style={{ padding: '0.75rem 1rem', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {scans.map((s, idx) => {
                const totalF = s.summary?.total_findings ?? 0;
                const isSelected = selectedForCompare.includes(s.id);
                return (
                  <tr key={s.id} style={{
                    borderBottom: '1px solid #f1f5f9',
                    backgroundColor: isSelected ? '#eff6ff' : (idx % 2 === 0 ? '#ffffff' : '#fcfcfd'),
                    transition: 'background-color 0.15s ease'
                  }}>
                    <td style={{ padding: '0.75rem 1rem' }}>
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onChange={() => toggleCompareSelection(s.id)}
                        title="Select for comparison"
                        style={{ cursor: 'pointer', accentColor: '#2563eb' }}
                      />
                    </td>
                    <td style={{ padding: '0.75rem 1rem' }}>
                      <div className="font-mono" style={{ fontSize: '0.8125rem', color: '#0f172a', fontWeight: '500', maxWidth: '320px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {s.target_reference}
                      </div>
                      <div style={{ fontSize: '0.6875rem', color: '#94a3b8' }}>
                        ID: {s.id.slice(0, 8)}
                      </div>
                    </td>
                    <td style={{ padding: '0.75rem 1rem', textTransform: 'uppercase', fontSize: '0.75rem', color: '#64748b', fontWeight: '500' }}>
                      {s.target_type}
                    </td>
                    <td style={{ padding: '0.75rem 1rem' }}>
                      <span style={{
                        fontSize: '0.6875rem',
                        fontWeight: '600',
                        padding: '2px 8px',
                        borderRadius: '6px',
                        textTransform: 'uppercase',
                        backgroundColor: s.status === 'completed' ? '#f0fdf4' :
                                         s.status === 'failed' || s.status === 'cancelled' ? '#fef2f2' : '#eff6ff',
                        border: `1px solid ${
                          s.status === 'completed' ? '#bbf7d0' :
                          s.status === 'failed' || s.status === 'cancelled' ? '#fecaca' : '#bfdbfe'
                        }`,
                        color: s.status === 'completed' ? '#166534' :
                               s.status === 'failed' || s.status === 'cancelled' ? '#991b1b' : '#1d4ed8'
                      }}>
                        {s.status}
                      </span>
                    </td>
                    <td style={{ padding: '0.75rem 1rem', color: '#475569' }}>
                      {s.scanned_files} / {s.total_files}
                    </td>
                    <td style={{ padding: '0.75rem 1rem' }}>
                      <span style={{
                        fontWeight: '700',
                        color: totalF > 0 ? '#dc2626' : '#16a34a'
                      }}>
                        {totalF}
                      </span>
                    </td>
                    <td style={{ padding: '0.75rem 1rem', fontSize: '0.75rem', color: '#64748b', whiteSpace: 'nowrap' }}>
                      {new Date(s.created_at).toLocaleString()}
                    </td>
                    <td style={{ padding: '0.75rem 1rem', textAlign: 'right', whiteSpace: 'nowrap' }}>
                      <button
                        type="button"
                        className="btn btn-outline"
                        style={{ padding: '0.35rem 0.75rem', fontSize: '0.75rem' }}
                        onClick={() => onSelectScan(s.id)}
                      >
                        View Results
                      </button>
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
