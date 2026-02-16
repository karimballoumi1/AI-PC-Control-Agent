import React, { useState, useEffect, useCallback, useRef } from 'react';
import './App.css';
import ChatPanel from './components/ChatPanel.jsx';
import ActionLog from './components/ActionLog.jsx';
import SafetyDashboard from './components/SafetyDashboard.jsx';
import ApprovalModal from './components/ApprovalModal.jsx';
import StatusBar from './components/StatusBar.jsx';
import { useChat } from './hooks/useApi.js';
import { getStatus, getActions, approveAction } from './utils/api.js';

function App() {
  const [sessionId] = useState(() => crypto.randomUUID());
  const [activeTab, setActiveTab] = useState('actions');
  const [status, setStatus] = useState(null);
  const [actions, setActions] = useState([]);
  const inputRef = useRef(null);

  const { messages, isLoading, send, pendingApproval, clearPendingApproval } = useChat(sessionId);

  // Poll system status
  useEffect(() => {
    const fetchStatus = async () => {
      try {
        const s = await getStatus();
        setStatus(s);
      } catch (e) {
        setStatus({ ollama_connected: false, active_sessions: 0, pending_approvals: 0, total_actions_executed: 0 });
      }
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 10000);
    return () => clearInterval(interval);
  }, []);

  // Poll actions
  useEffect(() => {
    const fetchActions = async () => {
      try {
        const data = await getActions(sessionId);
        setActions(data.actions || []);
      } catch (e) {
        // Backend not available
      }
    };

    fetchActions();
    const interval = setInterval(fetchActions, 5000);
    return () => clearInterval(interval);
  }, [sessionId]);

  // Handle send
  const handleSend = useCallback(async () => {
    const text = inputRef.current?.value?.trim();
    if (!text) return;

    inputRef.current.value = '';
    inputRef.current.style.height = 'auto';
    await send(text);

    // Refresh actions after send
    try {
      const data = await getActions(sessionId);
      setActions(data.actions || []);
    } catch (e) {}
  }, [send, sessionId]);

  // Handle key press
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Auto-resize textarea
  const handleInput = (e) => {
    const ta = e.target;
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 120) + 'px';
  };

  // Handle approval
  const handleApprove = async (actionId) => {
    try {
      await approveAction(actionId, true, sessionId);
      clearPendingApproval();
      // Refresh
      const data = await getActions(sessionId);
      setActions(data.actions || []);
    } catch (e) {
      console.error('Approval failed:', e);
    }
  };

  const handleReject = async (actionId) => {
    try {
      await approveAction(actionId, false, sessionId);
      clearPendingApproval();
    } catch (e) {
      console.error('Rejection failed:', e);
    }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-brand">
          <div className="header-logo">🤖</div>
          <div>
            <div className="header-title">AI PC Control Agent</div>
            <div className="header-subtitle">Secure Local Assistant — Ollama + LangGraph</div>
          </div>
        </div>
        <StatusBar status={status} />
      </header>

      {/* Main Chat */}
      <main className="main-panel">
        <ChatPanel messages={messages} isLoading={isLoading} />

        <div className="chat-input-area">
          <div className="chat-input-wrapper">
            <textarea
              ref={inputRef}
              className="chat-input"
              placeholder="Ask me to control files, open apps, browse the web, generate images..."
              onKeyDown={handleKeyDown}
              onInput={handleInput}
              rows={1}
              id="chat-input"
              disabled={isLoading}
            />
            <button
              className="send-btn"
              onClick={handleSend}
              disabled={isLoading}
              id="send-btn"
              title="Send message"
            >
              {isLoading ? (
                <span style={{ animation: 'spin 1s linear infinite', display: 'inline-block' }}>⟳</span>
              ) : '➤'}
            </button>
          </div>
          <div style={{
            marginTop: '6px',
            fontSize: '0.7rem',
            color: 'var(--text-muted)',
            textAlign: 'center',
          }}>
            Press Enter to send · Shift+Enter for new line · All actions are safety-validated
          </div>
        </div>
      </main>

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-tabs">
          <button
            className={`sidebar-tab ${activeTab === 'actions' ? 'active' : ''}`}
            onClick={() => setActiveTab('actions')}
          >
            📋 Actions
          </button>
          <button
            className={`sidebar-tab ${activeTab === 'safety' ? 'active' : ''}`}
            onClick={() => setActiveTab('safety')}
          >
            🛡️ Safety
          </button>
        </div>

        <div className="sidebar-content">
          {activeTab === 'actions' && <ActionLog actions={actions} />}
          {activeTab === 'safety' && <SafetyDashboard status={status} actions={actions} />}
        </div>
      </aside>

      {/* Approval Modal */}
      <ApprovalModal
        action={pendingApproval}
        onApprove={handleApprove}
        onReject={handleReject}
      />
    </div>
  );
}

export default App;
