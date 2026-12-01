import React, { useEffect, useState } from 'react';
import { getAdminConfig, reloadConfig } from '../api/client';

export default function RulesConfig() {
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [reloading, setReloading] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    loadConfig();
  }, []);

  async function loadConfig() {
    setLoading(true);
    try {
      const data = await getAdminConfig();
      setConfig(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleReload() {
    setReloading(true);
    setMessage('');
    try {
      const res = await reloadConfig();
      setMessage(`Configuration reloaded successfully (${res.patterns_loaded} patterns active).`);
      await loadConfig();
    } catch (e) {
      setError('Reload failed: ' + e.message);
    } finally {
      setReloading(false);
    }
  }

  if (loading) {
    return <div style={{ textAlign: 'center', padding: '3rem', color: '#64748b' }}>Loading configuration rules...</div>;
  }

  const patterns = config?.patterns || [];
  const riskRules = config?.risk_rules || {};
  const baseWeights = riskRules.entity_base_weights || {};

  return (
    <div style={{ maxWidth: '1280px', margin: '2rem auto', padding: '0 1rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.5rem', fontWeight: '700', color: '#0f172a', letterSpacing: '-0.02em' }}>
            External Rules & Patterns Configuration
          </h2>
          <p style={{ fontSize: '0.875rem', color: '#64748b' }}>
            Patterns and scoring weights are defined externally in YAML without modifying core scanner code.
          </p>
        </div>

        <button
          type="button"
          className="btn btn-primary"
          onClick={handleReload}
          disabled={reloading}
        >
          {reloading ? 'Reloading...' : '↻ Hot-Reload Configuration'}
        </button>
      </div>

      {message && (
        <div style={{ backgroundColor: '#f0fdf4', border: '1px solid #86efac', color: '#166534', padding: '0.75rem 1rem', borderRadius: '8px', marginBottom: '1.5rem', fontSize: '0.875rem' }}>
          {message}
        </div>
      )}

      {error && (
        <div style={{ backgroundColor: '#fef2f2', border: '1px solid #fecaca', color: '#991b1b', padding: '0.75rem 1rem', borderRadius: '8px', marginBottom: '1.5rem', fontSize: '0.875rem' }}>
          {error}
        </div>
      )}

      {/* Grid: Entity Base Weights + Proximity */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.5rem', marginBottom: '1.5rem' }}>
        {/* Base Weights Card */}
        <div className="card">
          <h3 style={{ fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem', color: '#0f172a' }}>
            Entity Base Weights
          </h3>
          <table style={{ width: '100%', fontSize: '0.875rem' }}>
            <tbody>
              {Object.entries(baseWeights).map(([entity, weight]) => (
                <tr key={entity} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '0.625rem 0', textTransform: 'capitalize', color: '#334155' }}>
                    {entity.replace('_', ' ')}
                  </td>
                  <td style={{ padding: '0.625rem 0', textAlign: 'right', fontWeight: '700', color: '#2563eb' }}>
                    {weight.toFixed(1)} / 10.0
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Risk Thresholds & Modifiers */}
        <div className="card">
          <h3 style={{ fontSize: '1.125rem', fontWeight: '600', marginBottom: '1rem', color: '#0f172a' }}>
            Severity Thresholds & Context Rules
          </h3>
          <div style={{ fontSize: '0.875rem', display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            <div>
              <span style={{ color: '#64748b' }}>Critical Severity:</span>
              <strong style={{ color: '#dc2626', marginLeft: '0.5rem' }}>Score &ge; 8.5</strong>
            </div>
            <div>
              <span style={{ color: '#64748b' }}>High Severity:</span>
              <strong style={{ color: '#ea580c', marginLeft: '0.5rem' }}>Score &ge; 6.0</strong>
            </div>
            <div>
              <span style={{ color: '#64748b' }}>Medium Severity:</span>
              <strong style={{ color: '#ca8a04', marginLeft: '0.5rem' }}>Score &ge; 3.5</strong>
            </div>
            <div>
              <span style={{ color: '#64748b' }}>Sensitive File Bonus (.env, keys):</span>
              <strong style={{ color: '#2563eb', marginLeft: '0.5rem' }}>+2.0 points</strong>
            </div>
            <div>
              <span style={{ color: '#64748b' }}>Proximity Bonus (co-located PII):</span>
              <strong style={{ color: '#2563eb', marginLeft: '0.5rem' }}>+2.5 points (&le; 5 lines)</strong>
            </div>
          </div>
        </div>
      </div>

      {/* Active Pattern Catalog */}
      <div className="card" style={{ padding: '0', overflow: 'hidden' }}>
        <div style={{ padding: '1rem 1.25rem', borderBottom: '1px solid #e2e8f0' }}>
          <h3 style={{ fontSize: '1.125rem', fontWeight: '600', color: '#0f172a' }}>
            Configured Regex Patterns ({patterns.length})
          </h3>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8125rem' }}>
            <thead>
              <tr style={{ backgroundColor: '#f8fafc', borderBottom: '1px solid #e2e8f0', color: '#64748b', textAlign: 'left', fontSize: '0.75rem', textTransform: 'uppercase', letterSpacing: '0.04em' }}>
                <th style={{ padding: '0.625rem 1rem' }}>Pattern ID</th>
                <th style={{ padding: '0.625rem 1rem' }}>Entity</th>
                <th style={{ padding: '0.625rem 1rem' }}>Validator</th>
                <th style={{ padding: '0.625rem 1rem' }}>Regular Expression</th>
                <th style={{ padding: '0.625rem 1rem' }}>Description</th>
              </tr>
            </thead>
            <tbody>
              {patterns.map(p => (
                <tr key={p.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
                  <td style={{ padding: '0.625rem 1rem', fontWeight: '600', color: '#0f172a' }}>{p.name}</td>
                  <td style={{ padding: '0.625rem 1rem', textTransform: 'uppercase', color: '#475569' }}>{p.entity_type}</td>
                  <td style={{ padding: '0.625rem 1rem', color: p.validator ? '#16a34a' : '#94a3b8', fontWeight: p.validator ? '600' : 'normal' }}>
                    {p.validator || 'None'}
                  </td>
                  <td className="font-mono" style={{ padding: '0.625rem 1rem', color: '#2563eb', maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {p.regex}
                  </td>
                  <td style={{ padding: '0.625rem 1rem', color: '#64748b' }}>{p.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
