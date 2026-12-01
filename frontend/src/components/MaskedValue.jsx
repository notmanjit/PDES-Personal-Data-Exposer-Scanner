import React, { useState } from 'react';
import { revealFinding } from '../api/client';

export default function MaskedValue({ findingId, maskedValue }) {
  const [revealed, setRevealed] = useState(null);
  const [loading, setLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  async function handleReveal() {
    if (revealed) {
      setRevealed(null);
      return;
    }
    setLoading(true);
    try {
      const data = await revealFinding(findingId);
      setRevealed(data.raw_value);
    } catch (e) {
      alert('Unable to reveal value: ' + e.message);
    } finally {
      setLoading(false);
    }
  }

  function handleCopy() {
    const val = revealed || maskedValue;
    navigator.clipboard.writeText(val);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.375rem' }}>
      <span className="font-mono" style={{
        backgroundColor: revealed ? '#fef2f2' : '#f8fafc',
        padding: '0.2rem 0.5rem',
        borderRadius: '4px',
        fontSize: '0.8125rem',
        border: revealed ? '1px solid #fecaca' : '1px solid #e2e8f0',
        color: revealed ? '#b91c1c' : '#334155',
        fontWeight: revealed ? '600' : '400'
      }}>
        {revealed || maskedValue}
      </span>

      <button
        type="button"
        onClick={handleReveal}
        disabled={loading}
        title={revealed ? "Hide raw secret" : "Reveal sensitive secret"}
        style={{
          background: '#ffffff',
          border: '1px solid #cbd5e1',
          cursor: 'pointer',
          color: '#475569',
          fontSize: '0.75rem',
          padding: '2px 7px',
          borderRadius: '4px',
          fontWeight: '500'
        }}
      >
        {loading ? '...' : (revealed ? 'Hide' : 'Show')}
      </button>

      <button
        type="button"
        onClick={handleCopy}
        title="Copy secret to clipboard"
        style={{
          background: '#ffffff',
          border: '1px solid #cbd5e1',
          cursor: 'pointer',
          color: copied ? '#16a34a' : '#475569',
          fontSize: '0.75rem',
          padding: '2px 7px',
          borderRadius: '4px',
          fontWeight: '500'
        }}
      >
        {copied ? 'Copied' : 'Copy'}
      </button>
    </div>
  );
}
