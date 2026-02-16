import React from 'react';

export default function SafetyDashboard({ status, actions }) {
  const safeCount = actions.filter(a => (a.tool_call?.action_type || '').toUpperCase() === 'SAFE').length;
  const riskyCount = actions.filter(a => (a.tool_call?.action_type || '').toUpperCase() === 'RISKY').length;
  const criticalCount = actions.filter(a => (a.tool_call?.action_type || '').toUpperCase() === 'CRITICAL').length;
  const blockedCount = actions.filter(a => (a.tool_call?.action_type || '').toUpperCase() === 'BLOCKED').length;

  return (
    <div>
      {/* Connection Status */}
      <div className="glass-card" style={{ padding: 'var(--space-md)', marginBottom: 'var(--space-md)' }}>
        <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '8px' }}>
          System Status
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.85rem' }}>
            <span style={{ color: 'var(--text-secondary)' }}>Ollama</span>
            <span style={{ color: status?.ollama_connected ? 'var(--success)' : 'var(--danger)' }}>
              {status?.ollama_connected ? '● Connected' : '● Offline'}
            </span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.85rem' }}>
            <span style={{ color: 'var(--text-secondary)' }}>Sessions</span>
            <span style={{ color: 'var(--text-primary)' }}>{status?.active_sessions || 0}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.85rem' }}>
            <span style={{ color: 'var(--text-secondary)' }}>Uptime</span>
            <span style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontSize: '0.8rem' }}>
              {status?.uptime_seconds ? `${Math.floor(status.uptime_seconds / 60)}m ${Math.floor(status.uptime_seconds % 60)}s` : '--'}
            </span>
          </div>
        </div>
      </div>

      {/* Safety Stats */}
      <div className="safety-stats">
        <div className="stat-card">
          <div className="stat-value" style={{ color: 'var(--success)' }}>{safeCount}</div>
          <div className="stat-label">Safe</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: 'var(--warning)' }}>{riskyCount}</div>
          <div className="stat-label">Risky</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: 'var(--danger)' }}>{criticalCount}</div>
          <div className="stat-label">Critical</div>
        </div>
        <div className="stat-card">
          <div className="stat-value" style={{ color: 'var(--text-muted)' }}>{blockedCount}</div>
          <div className="stat-label">Blocked</div>
        </div>
      </div>

      {/* Pending Approvals */}
      {status?.pending_approvals > 0 && (
        <div style={{
          padding: 'var(--space-md)',
          background: 'var(--warning-glow)',
          border: '1px solid rgba(255, 165, 2, 0.3)',
          borderRadius: 'var(--radius-md)',
          marginTop: 'var(--space-md)',
        }}>
          <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--warning)' }}>
            ⚠️ {status.pending_approvals} action(s) awaiting approval
          </div>
        </div>
      )}

      {/* Security Rules */}
      <div style={{ marginTop: 'var(--space-md)' }}>
        <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '8px' }}>
          Security Rules
        </div>
        {[
          { icon: '🔒', text: 'Files restricted to workspace' },
          { icon: '🛡️', text: 'System32 access blocked' },
          { icon: '👤', text: 'RISKY/CRITICAL require approval' },
          { icon: '🚫', text: 'No self-modification allowed' },
          { icon: '📝', text: 'All actions logged' },
        ].map((rule, i) => (
          <div key={i} style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '4px 0',
            fontSize: '0.8rem',
            color: 'var(--text-secondary)',
          }}>
            <span>{rule.icon}</span>
            <span>{rule.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
