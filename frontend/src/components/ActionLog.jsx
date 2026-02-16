import React from 'react';

export default function ActionLog({ actions }) {
  const getBadgeClass = (type) => {
    switch (type?.toUpperCase()) {
      case 'SAFE': return 'badge badge-safe';
      case 'RISKY': return 'badge badge-risky';
      case 'CRITICAL': return 'badge badge-critical';
      case 'BLOCKED': return 'badge badge-blocked';
      default: return 'badge';
    }
  };

  const getStatusIcon = (status) => {
    switch (status?.toUpperCase()) {
      case 'EXECUTED': return '✅';
      case 'APPROVED': return '👍';
      case 'PENDING': return '⏳';
      case 'REJECTED': return '❌';
      case 'FAILED': return '💥';
      default: return '❓';
    }
  };

  if (actions.length === 0) {
    return (
      <div style={{
        padding: 'var(--space-xl)',
        textAlign: 'center',
        color: 'var(--text-muted)',
        fontSize: '0.85rem',
      }}>
        <div style={{ fontSize: '2rem', marginBottom: '8px', opacity: 0.5 }}>📋</div>
        No actions yet. Start chatting to see the action log.
      </div>
    );
  }

  return (
    <div>
      {actions.map((action, index) => (
        <div key={index} className="action-item">
          <div className="action-header">
            <span className="action-tool">
              {getStatusIcon(action.status)} {action.tool_call?.tool || action.tool}
            </span>
            <span className={getBadgeClass(action.tool_call?.action_type || action.action_type)}>
              {action.tool_call?.action_type || action.action_type}
            </span>
          </div>
          <div className="action-reasoning">
            {action.tool_call?.reasoning || action.reasoning || 'No reasoning provided'}
          </div>
          {action.tool_call?.parameters && Object.keys(action.tool_call.parameters).length > 0 && (
            <div style={{
              marginTop: '6px',
              padding: '6px 8px',
              background: 'rgba(0,0,0,0.2)',
              borderRadius: '6px',
              fontFamily: 'var(--font-mono)',
              fontSize: '0.7rem',
              color: 'var(--text-muted)',
              wordBreak: 'break-all',
            }}>
              {JSON.stringify(action.tool_call.parameters, null, 0).substring(0, 150)}
            </div>
          )}
          <div className="action-time">
            {action.timestamp ? new Date(action.timestamp).toLocaleTimeString() : ''}
          </div>
        </div>
      ))}
    </div>
  );
}
