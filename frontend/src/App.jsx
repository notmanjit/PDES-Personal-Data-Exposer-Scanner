import React, { useState } from 'react';
import Navbar from './components/Navbar';
import NewScan from './pages/NewScan';
import ScanProgress from './pages/ScanProgress';
import Results from './pages/Results';
import History from './pages/History';
import CompareScans from './pages/CompareScans';
import RulesConfig from './pages/RulesConfig';

export default function App() {
  const [activeTab, setActiveTab] = useState('new-scan');
  const [currentScanId, setCurrentScanId] = useState(null);
  const [compareIds, setCompareIds] = useState({ base: null, target: null });

  function handleScanStarted(scanId) {
    setCurrentScanId(scanId);
    setActiveTab('progress');
  }

  function handleViewResults(scanId) {
    setCurrentScanId(scanId);
    setActiveTab('results');
  }

  function handleCompare(baseId, targetId) {
    setCompareIds({ base: baseId, target: targetId });
    setActiveTab('compare');
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Navbar activeTab={activeTab} setActiveTab={setActiveTab} />

      <main style={{ flex: 1, paddingBottom: '3rem' }}>
        {activeTab === 'new-scan' && (
          <NewScan onScanStarted={handleScanStarted} />
        )}

        {activeTab === 'progress' && currentScanId && (
          <ScanProgress
            scanId={currentScanId}
            onViewResults={handleViewResults}
          />
        )}

        {activeTab === 'results' && (
          <Results scanId={currentScanId} />
        )}

        {activeTab === 'history' && (
          <History
            onSelectScan={handleViewResults}
            onCompare={handleCompare}
          />
        )}

        {activeTab === 'compare' && (
          <CompareScans
            baseScanId={compareIds.base}
            targetScanId={compareIds.target}
            onBack={() => setActiveTab('history')}
          />
        )}

        {activeTab === 'admin-rules' && (
          <RulesConfig />
        )}
      </main>

      <footer style={{
        textAlign: 'center',
        padding: '1.5rem',
        borderTop: '1px solid #e2e8f0',
        backgroundColor: '#ffffff',
        color: '#64748b',
        fontSize: '0.8125rem'
      }}>
        Personal Data Exposure Scanner (PDES) &bull; Software Engineering Lab &bull; CSMC502
      </footer>
    </div>
  );
}
