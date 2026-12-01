const API_BASE = '/api';

export async function createScan(payload) {
  const res = await fetch(`${API_BASE}/scans`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'Failed to initiate scan' }));
    throw new Error(err.detail || 'Scan creation failed');
  }
  return res.json();
}

export async function uploadFileAndScan(file) {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE}/scans/upload`, {
    method: 'POST',
    body: formData
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: 'File upload failed' }));
    throw new Error(err.detail || 'Upload failed');
  }
  return res.json();
}

export async function getScanStatus(scanId) {
  const res = await fetch(`${API_BASE}/scans/${scanId}`);
  if (!res.ok) throw new Error('Failed to retrieve scan status');
  return res.json();
}

export async function cancelScan(scanId) {
  const res = await fetch(`${API_BASE}/scans/${scanId}/cancel`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to cancel scan');
  return res.json();
}

export async function listScans(limit = 50) {
  const res = await fetch(`${API_BASE}/scans?limit=${limit}`);
  if (!res.ok) throw new Error('Failed to fetch scans history');
  return res.json();
}

export async function getScanFindings(scanId, filters = {}) {
  const params = new URLSearchParams();
  if (filters.risk_level) params.append('risk_level', filters.risk_level);
  if (filters.entity_type) params.append('entity_type', filters.entity_type);
  if (filters.file_path) params.append('file_path', filters.file_path);
  if (filters.limit) params.append('limit', filters.limit);
  if (filters.offset) params.append('offset', filters.offset);

  const res = await fetch(`${API_BASE}/scans/${scanId}/findings?${params.toString()}`);
  if (!res.ok) throw new Error('Failed to fetch findings');
  return res.json();
}

export async function getScanSummary(scanId) {
  const res = await fetch(`${API_BASE}/scans/${scanId}/summary`);
  if (!res.ok) throw new Error('Failed to fetch summary');
  return res.json();
}

export async function getScanFiles(scanId) {
  const res = await fetch(`${API_BASE}/scans/${scanId}/files`);
  if (!res.ok) throw new Error('Failed to fetch scanned files list');
  return res.json();
}

export async function revealFinding(findingId) {
  const res = await fetch(`${API_BASE}/findings/${findingId}/reveal`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reveal raw finding');
  return res.json();
}

export async function compareScans(baseId, targetId) {
  const res = await fetch(`${API_BASE}/scans/compare/${baseId}/${targetId}`);
  if (!res.ok) throw new Error('Failed to compare scans');
  return res.json();
}

export async function getAdminConfig() {
  const res = await fetch(`${API_BASE}/admin/config`);
  if (!res.ok) throw new Error('Failed to retrieve system configuration');
  return res.json();
}

export async function reloadConfig() {
  const res = await fetch(`${API_BASE}/admin/config/reload`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reload configuration');
  return res.json();
}

export function getExportCsvUrl(scanId) {
  return `${API_BASE}/scans/${scanId}/export/csv`;
}

export function getExportPdfUrl(scanId) {
  return `${API_BASE}/scans/${scanId}/export/pdf`;
}
