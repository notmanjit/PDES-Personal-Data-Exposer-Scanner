import React, { useEffect, useState } from 'react';
import SummaryCards from '../components/SummaryCards';
import FindingsTable from '../components/FindingsTable';
import { getScanStatus, getScanFindings, getScanFiles, getExportCsvUrl, getExportPdfUrl } from '../api/client';

export default function Results({ scanId }) {
  const [scan, setScan] = useState(null);
  const [findings, setFindings] = useState([]);
  const [files, setFiles] = useState([]);
  const [showFilesModal, setShowFilesModal] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!scanId) return;
    loadData();
  }, [scanId]);

  async function loadData(filters = {}) {
    setLoading(true);
    setError('');
    try {
      const [scanData, findingsData] = await Promise.all([
        getScanStatus(scanId),
        getScanFindings(scanId, filters)
      ]);
      setScan(scanData);
      setFindings(findingsData);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadFilesList() {
    try {
      const fileList = await getScanFiles(scanId);
      setFiles(fileList);
      setShowFilesModal(true);
    } catch (e) {
      alert('Failed loading files: ' + e.message);
    }
  }

  if (!scanId) {
    return (
      <div className="card" style={{ maxWidth: '600px', margin: '3rem auto', textAlign: 'center' }}>
        <h3 style={{ marginBottom: '0.5rem', color: '#0f172a', fontWeight: '600' }}>No Scan Selected</h3>
        <p style={{ color: '#64748b' }}>Please start a new scan or select one from the history tab.</p>
      </div>
    );
  }

  if (loading && !scan) {
    return (
      <div style={{ textAlign: 'center', padding: '4rem 1rem', color: '#64748b' }}>
        <p>Loading scan results and analysis...</p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: '1280px', margin: '1.5rem auto', padding: '0 1rem' }}>
      {/* Header & Export Actions */}
      <div style={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '1rem',
        marginBottom: '1.5rem',
        paddingBottom: '1rem',
        borderBottom: '1px solid #e2e8f0'
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <h2 style={{ fontSize: '1.5rem', fontWeight: '700', color: '#0f172a', letterSpacing: '-0.02em' }}>
              Exposure Findings
            </h2>
            <span style={{
              fontSize: '0.75rem',
              backgroundColor: '#f1f5f9',
              border: '1px solid #e2e8f0',
              padding: '0.2rem 0.6rem',
              borderRadius: '6px',
              fontFamily: 'monospace',
              color: '#475569',
              fontWeight: '500'
            }}>
              ID: {scanId.slice(0, 8)}
            </span>
          </div>
          <p style={{ fontSize: '0.875rem', color: '#64748b', marginTop: '0.25rem' }}>
            Target: <span className="font-mono" style={{ color: '#0f172a', fontWeight: '500' }}>{scan?.target_reference}</span>
            {' '}&bull; Scanned {scan?.scanned_files} files &bull; {scan?.created_at ? new Date(scan.created_at).toLocaleString() : ''}
          </p>
        </div>

        {/* Export Controls */}
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <button
            type="button"
            className="btn btn-outline"
            onClick={loadFilesList}
            title="Inspect scanned, skipped, and error files"
          >
            File Manifest ({scan?.total_files})
          </button>

          <a
            href={getExportCsvUrl(scanId)}
            download
            className="btn btn-secondary"
            title="Export findings as CSV spreadsheet"
          >
            Export CSV
          </a>

          <a
            href={getExportPdfUrl(scanId)}
            download
            className="btn btn-primary"
            title="Generate executive PDF report"
          >
            Export PDF Report
          </a>
        </div>
      </div>

      {error && (
        <div style={{ backgroundColor: '#fef2f2', border: '1px solid #fecaca', color: '#991b1b', padding: '0.75rem 1rem', borderRadius: '8px', marginBottom: '1.5rem', fontSize: '0.875rem' }}>
          {error}
        </div>
      )}

      {/* Summary Cards by Risk Level */}
      <SummaryCards summary={scan?.summary || {}} />

      {/* Findings Table with Filters */}
      <FindingsTable findings={findings} onFilterChange={(filters) => loadData(filters)} />

      {/* File Manifest Modal */}
      {showFilesModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          backgroundColor: 'rgba(15, 23, 42, 0.45)',
          backdropFilter: 'blur(3px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 100
        }}>
          <div className="card" style={{ maxWidth: '850px', width: '92%', maxHeight: '80vh', overflowY: 'auto', boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <div>
                <h3 style={{ fontSize: '1.125rem', fontWeight: '700', color: '#0f172a' }}>Scanned Files Manifest</h3>
                <p style={{ fontSize: '0.8125rem', color: '#64748b' }}>Complete list of files processed, skipped, or failed during this scan.</p>
              </div>
              <button
                type="button"
                className="btn btn-outline"
                style={{ padding: '0.35rem 0.75rem', fontSize: '0.8125rem' }}
                onClick={() => setShowFilesModal(false)}
              >
                ✕ Close
              </button>
            </div>
            <table style={{ width: '100%', fontSize: '0.8125rem', borderCollapse: 'collapse' }}>
              <thead>
                <tr style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', textAlign: 'left', color: '#64748b', fontSize: '0.75rem', textTransform: 'uppercase' }}>
                  <th style={{ padding: '0.625rem 0.75rem' }}>Status</th>
                  <th style={{ padding: '0.625rem 0.75rem' }}>Path</th>
                  <th style={{ padding: '0.625rem 0.75rem' }}>Type</th>
                  <th style={{ padding: '0.625rem 0.75rem' }}>Details</th>
                </tr>
              </thead>
              <tbody>
                {files.map(file => (
                  <tr key={file.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                    <td style={{ padding: '0.625rem 0.75rem' }}>
                      <span style={{
                        padding: '2px 8px',
                        borderRadius: '6px',
                        fontSize: '0.6875rem',
                        fontWeight: '600',
                        textTransform: 'uppercase',
                        backgroundColor: file.scan_status === 'scanned' ? '#f0fdf4' :
                                         file.scan_status === 'skipped' ? '#f8fafc' : '#fef2f2',
                        border: `1px solid ${
                          file.scan_status === 'scanned' ? '#bbf7d0' :
                          file.scan_status === 'skipped' ? '#e2e8f0' : '#fecaca'
                        }`,
                        color: file.scan_status === 'scanned' ? '#166534' :
                               file.scan_status === 'skipped' ? '#64748b' : '#991b1b'
                      }}>
                        {file.scan_status}
                      </span>
                    </td>
                    <td className="font-mono" style={{ padding: '0.625rem 0.75rem', color: '#0f172a', fontSize: '0.75rem' }}>{file.file_path}</td>
                    <td style={{ padding: '0.625rem 0.75rem', color: '#64748b', fontSize: '0.75rem' }}>{file.file_type}</td>
                    <td style={{ padding: '0.625rem 0.75rem', color: '#64748b', fontSize: '0.75rem' }}>{file.error_message || 'OK'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
