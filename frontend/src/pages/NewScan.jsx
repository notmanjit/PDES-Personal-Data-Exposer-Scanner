import React, { useState } from 'react';
import { createScan, uploadFileAndScan } from '../api/client';

export default function NewScan({ onScanStarted }) {
  const [targetType, setTargetType] = useState('folder'); // 'folder', 'repo', 'upload'
  const [targetRef, setTargetRef] = useState('');
  const [uploadedFile, setUploadedFile] = useState(null);
  const [customIncludes, setCustomIncludes] = useState('');
  const [customExcludes, setCustomExcludes] = useState('node_modules, .git, venv');
  const [scanCommitHistory, setScanCommitHistory] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      let scanData;
      if (targetType === 'upload') {
        if (!uploadedFile) {
          throw new Error('Please choose a file to upload');
        }
        scanData = await uploadFileAndScan(uploadedFile);
      } else {
        if (!targetRef.trim()) {
          throw new Error(targetType === 'folder' ? 'Folder path is required' : 'Git repository URL is required');
        }

        const payload = {
          target_type: targetType,
          target_reference: targetRef.trim(),
          custom_includes: customIncludes.trim() ? customIncludes.split(',').map(s => s.trim()) : null,
          custom_excludes: customExcludes.trim() ? customExcludes.split(',').map(s => s.trim()) : null,
          scan_commit_history: scanCommitHistory
        };
        scanData = await createScan(payload);
      }

      onScanStarted(scanData.id);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: '680px', margin: '2.5rem auto', padding: '0 1rem' }}>
      <div className="card" style={{ padding: '2rem' }}>
        <h2 style={{ fontSize: '1.25rem', fontWeight: '700', marginBottom: '0.25rem', color: '#0f172a' }}>
          Start a New Scan
        </h2>
        <p style={{ fontSize: '0.875rem', color: '#64748b', marginBottom: '1.75rem' }}>
          Scan local directories, Git repositories, or individual files for exposed credentials and sensitive data.
        </p>

        {error && (
          <div style={{
            backgroundColor: '#fef2f2',
            border: '1px solid #fecaca',
            color: '#b91c1c',
            padding: '0.75rem 1rem',
            borderRadius: '6px',
            marginBottom: '1.5rem',
            fontSize: '0.875rem'
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          {/* Target Type Selector Segmented Tabs */}
          <div style={{
            display: 'inline-flex',
            backgroundColor: '#f1f5f9',
            padding: '4px',
            borderRadius: '8px',
            gap: '4px',
            marginBottom: '1.5rem',
            width: '100%'
          }}>
            <button
              type="button"
              onClick={() => setTargetType('folder')}
              style={{
                flex: 1,
                padding: '0.5rem',
                border: 'none',
                borderRadius: '6px',
                fontSize: '0.875rem',
                fontWeight: targetType === 'folder' ? '600' : '500',
                backgroundColor: targetType === 'folder' ? '#ffffff' : 'transparent',
                color: targetType === 'folder' ? '#0f172a' : '#64748b',
                boxShadow: targetType === 'folder' ? '0 1px 2px rgba(0,0,0,0.06)' : 'none',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              Local Folder
            </button>
            <button
              type="button"
              onClick={() => setTargetType('repo')}
              style={{
                flex: 1,
                padding: '0.5rem',
                border: 'none',
                borderRadius: '6px',
                fontSize: '0.875rem',
                fontWeight: targetType === 'repo' ? '600' : '500',
                backgroundColor: targetType === 'repo' ? '#ffffff' : 'transparent',
                color: targetType === 'repo' ? '#0f172a' : '#64748b',
                boxShadow: targetType === 'repo' ? '0 1px 2px rgba(0,0,0,0.06)' : 'none',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              Git Repository
            </button>
            <button
              type="button"
              onClick={() => setTargetType('upload')}
              style={{
                flex: 1,
                padding: '0.5rem',
                border: 'none',
                borderRadius: '6px',
                fontSize: '0.875rem',
                fontWeight: targetType === 'upload' ? '600' : '500',
                backgroundColor: targetType === 'upload' ? '#ffffff' : 'transparent',
                color: targetType === 'upload' ? '#0f172a' : '#64748b',
                boxShadow: targetType === 'upload' ? '0 1px 2px rgba(0,0,0,0.06)' : 'none',
                cursor: 'pointer',
                transition: 'all 0.15s ease'
              }}
            >
              Upload File
            </button>
          </div>

          {/* Target Reference Input */}
          {targetType === 'folder' && (
            <div style={{ marginBottom: '1.25rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <label style={{ fontSize: '0.875rem', fontWeight: '500', color: '#0f172a' }}>
                  Directory Path
                </label>
                <button
                  type="button"
                  onClick={() => setTargetRef('./sample_data')}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: '#2563eb',
                    fontSize: '0.75rem',
                    cursor: 'pointer',
                    fontWeight: '500'
                  }}
                >
                  Use sample data (./sample_data)
                </button>
              </div>
              <input
                type="text"
                className="input"
                placeholder="e.g. C:\Projects\MyRepo or ./sample_data"
                value={targetRef}
                onChange={(e) => setTargetRef(e.target.value)}
              />
            </div>
          )}

          {targetType === 'repo' && (
            <div style={{ marginBottom: '1.25rem' }}>
              <label style={{ display: 'block', fontSize: '0.875rem', fontWeight: '500', marginBottom: '0.5rem', color: '#0f172a' }}>
                Git Repository URL
              </label>
              <input
                type="text"
                className="input"
                placeholder="https://github.com/org/repo.git"
                value={targetRef}
                onChange={(e) => setTargetRef(e.target.value)}
              />
              <div style={{ marginTop: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <input
                  type="checkbox"
                  id="scanCommit"
                  checked={scanCommitHistory}
                  onChange={(e) => setScanCommitHistory(e.target.checked)}
                />
                <label htmlFor="scanCommit" style={{ fontSize: '0.8125rem', color: '#475569' }}>
                  Scan Git commit history for previously deleted secrets
                </label>
              </div>
            </div>
          )}

          {targetType === 'upload' && (
            <div style={{ marginBottom: '1.25rem' }}>
              <label style={{ display: 'block', fontSize: '0.875rem', fontWeight: '500', marginBottom: '0.5rem', color: '#0f172a' }}>
                Select File
              </label>
              <input
                type="file"
                className="input"
                onChange={(e) => setUploadedFile(e.target.files[0])}
              />
              <span style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.375rem', display: 'block' }}>
                Supported: .txt, .py, .js, .json, .env, .csv, .docx, .pdf, .xlsx
              </span>
            </div>
          )}

          {/* Filtering Options */}
          <div style={{
            backgroundColor: '#f8fafc',
            padding: '1.25rem',
            borderRadius: '8px',
            marginBottom: '1.5rem',
            border: '1px solid #e2e8f0'
          }}>
            <h4 style={{ fontSize: '0.8125rem', fontWeight: '600', color: '#0f172a', marginBottom: '0.75rem' }}>
              File Ingestion Filters
            </h4>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div>
                <label style={{ fontSize: '0.75rem', color: '#64748b', display: 'block', marginBottom: '0.25rem' }}>
                  Include Extensions (comma-separated)
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder=".py, .env, .csv"
                  value={customIncludes}
                  onChange={(e) => setCustomIncludes(e.target.value)}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.75rem', color: '#64748b', display: 'block', marginBottom: '0.25rem' }}>
                  Exclude Directories or Files
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="node_modules, .git, data.js"
                  value={customExcludes}
                  onChange={(e) => setCustomExcludes(e.target.value)}
                />
              </div>
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary"
            disabled={loading}
            style={{ width: '100%', padding: '0.625rem' }}
          >
            {loading ? 'Starting Scan...' : 'Start Security Scan'}
          </button>
        </form>
      </div>
    </div>
  );
}
