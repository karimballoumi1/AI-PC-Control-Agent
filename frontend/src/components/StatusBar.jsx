import React from 'react';

export default function StatusBar({ status }) {
  return (
    <div className="header-status">
      <div className="status-indicator">
        <div className={`status-dot ${status?.ollama_connected ? '' : 'offline'}`}></div>
        <span>{status?.ollama_connected ? 'Ollama Online' : 'Ollama Offline'}</span>
      </div>
      
      <div className="status-indicator">
        <span style={{ fontSize: '0.8rem' }}>🛡️</span>
        <span>{status?.total_actions_executed || 0} actions</span>
      </div>

      {status?.pending_approvals > 0 && (
        <div className="status-indicator" style={{ color: 'var(--warning)' }}>
          <span>⚠️</span>
          <span>{status.pending_approvals} pending</span>
        </div>
      )}
    </div>
  );
}
