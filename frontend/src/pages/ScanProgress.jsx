import React, { useEffect, useState } from 'react';
import { getScanStatus, cancelScan } from '../api/client';

export default function ScanProgress({ scanId, onViewResults }) {
  const [scan, setScan] = useState(null);
  const [error, setError] = useState('');
  const [cancelling, setCancelling] = useState(false);

  useEffect(() => {
    let intervalId;

    async function poll() {
      try {
        const data = await getScanStatus(scanId);
        setScan(data);
        if (data.status === 'completed' || data.status === 'failed' || data.status === 'cancelled') {
          clearInterval(intervalId);
        }
      } catch (e) {
        setError(e.message);
      }
    }

    poll();
    intervalId = setInterval(poll, 1200);

    return () => clearInterval(intervalId);
  }, [scanId]);

  async function handleCancel() {
    setCancelling(true);
    try {
      await cancelScan(scanId);
    } catch (e) {
      alert('Cancel failed: ' + e.message);
    } finally {
      setCancelling(false);
    }
  }

  if (error) {
    return (
      <div className="card" style={{ maxWidth: '600px', margin: '3rem auto', textAlign: 'center' }}>
        <h3 style={{ color: '#b91c1c', marginBottom: '0.5rem' }}>Error Loading Scan</h3>
        <p style={{ color: '#64748b' }}>{error}</p>
      </div>
    );
  }

  if (!scan) {
    return (
      <div className="card" style={{ maxWidth: '600px', margin: '3rem auto', textAlign: 'center' }}>
        <p style={{ color: '#64748b' }}>Connecting to scanner...</p>
      </div>
    );
  }

  const total = scan.total_files || 1;
  const done = scan.scanned_files + scan.skipped_files + scan.error_files;
  const pct = Math.min(100, Math.round((done / Math.max(1, total)) * 100));
  const isFinished = ['completed', 'failed', 'cancelled'].includes(scan.status);

  return (
    <div style={{ maxWidth: '640px', margin: '3rem auto', padding: '0 1rem' }}>
      <div className="card" style={{ textAlign: 'center', padding: '2.5rem 2rem' }}>
        <span style={{
          fontSize: '0.75rem',
          fontWeight: '600',
          textTransform: 'uppercase',
          letterSpacing: '0.04em',
          padding: '0.25rem 0.75rem',
          borderRadius: '4px',
          border: '1px solid transparent',
          backgroundColor: scan.status === 'completed' ? '#dcfce7' :
                           scan.status === 'failed' || scan.status === 'cancelled' ? '#fef2f2' : '#eff6ff',
          color: scan.status === 'completed' ? '#166534' :
                 scan.status === 'failed' || scan.status === 'cancelled' ? '#991b1b' : '#1d4ed8',
          borderColor: scan.status === 'completed' ? '#bbf7d0' :
                       scan.status === 'failed' || scan.status === 'cancelled' ? '#fecaca' : '#bfdbfe'
        }}>
          {scan.status}
        </span>

        <h3 style={{ fontSize: '1.25rem', fontWeight: '700', marginTop: '1rem', marginBottom: '0.25rem', color: '#0f172a' }}>
          {scan.status === 'completed' ? 'Scan Completed' :
           scan.status === 'cancelled' ? 'Scan Cancelled' :
           scan.status === 'failed' ? 'Scan Failed' : 'Scanning Files...'}
        </h3>
        <p className="font-mono" style={{ fontSize: '0.8125rem', color: '#64748b', marginBottom: '1.75rem' }}>
          {scan.target_reference}
        </p>

        {/* Progress Bar */}
        <div style={{
          backgroundColor: '#e2e8f0',
          height: '8px',
          borderRadius: '4px',
          overflow: 'hidden',
          marginBottom: '1.5rem'
        }}>
          <div style={{
            backgroundColor: scan.status === 'completed' ? '#16a34a' : '#2563eb',
            width: `${pct}%`,
            height: '100%',
            transition: 'width 0.3s ease'
          }} />
        </div>

        {/* Progress Counters */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(4, 1fr)',
          gap: '0.75rem',
          backgroundColor: '#f8fafc',
          padding: '1rem',
          borderRadius: '8px',
          border: '1px solid #e2e8f0',
          marginBottom: '1.75rem',
          fontSize: '0.75rem',
          color: '#64748b'
        }}>
          <div>
            <div style={{ fontSize: '1.25rem', fontWeight: '700', color: '#0f172a' }}>{scan.total_files}</div>
            <div>Total Files</div>
          </div>
          <div>
            <div style={{ fontSize: '1.25rem', fontWeight: '700', color: '#16a34a' }}>{scan.scanned_files}</div>
            <div>Scanned</div>
          </div>
          <div>
            <div style={{ fontSize: '1.25rem', fontWeight: '700', color: '#64748b' }}>{scan.skipped_files}</div>
            <div>Skipped</div>
          </div>
          <div>
            <div style={{ fontSize: '1.25rem', fontWeight: '700', color: '#dc2626' }}>{scan.error_files}</div>
            <div>Errors</div>
          </div>
        </div>

        {/* Completion Notification Summary */}
        {scan.status === 'completed' && scan.summary && (
          <div style={{
            backgroundColor: '#f0fdf4',
            border: '1px solid #bbf7d0',
            borderRadius: '8px',
            padding: '1rem 1.25rem',
            marginBottom: '1.75rem',
            textAlign: 'left'
          }}>
            <p style={{ fontWeight: '600', color: '#166534', marginBottom: '0.25rem', fontSize: '0.875rem' }}>
              Exposure Summary
            </p>
            <p style={{ fontSize: '0.875rem', color: '#334155' }}>
              Detected <strong>{scan.summary.total_findings || 0}</strong> sensitive findings:
              {' '}{scan.summary.critical || 0} Critical, {scan.summary.high || 0} High, {scan.summary.medium || 0} Medium, {scan.summary.low || 0} Low.
            </p>
          </div>
        )}

        {/* Actions */}
        <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'center' }}>
          {!isFinished && (
            <button
              type="button"
              className="btn btn-danger"
              onClick={handleCancel}
              disabled={cancelling}
            >
              {cancelling ? 'Cancelling...' : 'Cancel Scan'}
            </button>
          )}

          {isFinished && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => onViewResults(scan.id)}
            >
              View Findings Dashboard →
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
