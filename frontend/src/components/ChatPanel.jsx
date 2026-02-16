import React, { useRef, useEffect } from 'react';

export default function ChatPanel({ messages, isLoading }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const formatContent = (content) => {
    // Basic markdown-like formatting
    return content
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\*(.*?)\*/g, '<em>$1</em>')
      .replace(/`([^`]+)`/g, '<code>$1</code>')
      .replace(/```([\s\S]*?)```/g, '<pre>$1</pre>');
  };

  return (
    <div className="chat-messages" id="chat-messages">
      {messages.length === 0 && (
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          height: '100%',
          gap: '16px',
          opacity: 0.6,
        }}>
          <div style={{ fontSize: '3rem' }}>🤖</div>
          <div style={{ fontSize: '1.2rem', fontWeight: 600, color: 'var(--text-secondary)' }}>
            AI PC Control Agent
          </div>
          <div style={{ fontSize: '0.875rem', color: 'var(--text-muted)', textAlign: 'center', maxWidth: '400px' }}>
            I can control your files, open apps, automate browsers, generate images, and more — all safely on your local machine.
          </div>
          <div style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '8px',
            justifyContent: 'center',
            marginTop: '8px',
          }}>
            {[
              '📁 Create a project',
              '🌐 Open YouTube',
              '🖼️ Generate an image',
              '📸 Capture my screen',
              '💻 Open VS Code',
            ].map((suggestion, i) => (
              <div key={i} style={{
                padding: '6px 14px',
                background: 'var(--bg-glass)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius-full)',
                fontSize: '0.8rem',
                color: 'var(--text-secondary)',
                cursor: 'default',
              }}>
                {suggestion}
              </div>
            ))}
          </div>
        </div>
      )}

      {messages.map((msg, index) => (
        <div
          key={index}
          className={`message ${msg.role === 'user' ? 'message-user' : 'message-assistant'} ${msg.isError ? 'message-error' : ''}`}
          style={msg.isError ? { borderColor: 'var(--danger)', background: 'var(--danger-glow)' } : {}}
        >
          <div className="message-label">
            {msg.role === 'user' ? '👤 You' : '🤖 Agent'}
          </div>
          <div
            className="message-content"
            dangerouslySetInnerHTML={{ __html: formatContent(msg.content) }}
          />
          {msg.requiresApproval && (
            <div style={{
              marginTop: '8px',
              padding: '6px 12px',
              background: 'var(--warning-glow)',
              border: '1px solid rgba(255, 165, 2, 0.3)',
              borderRadius: 'var(--radius-sm)',
              fontSize: '0.8rem',
              color: 'var(--warning)',
            }}>
              ⚠️ Awaiting your approval
            </div>
          )}
        </div>
      ))}

      {isLoading && (
        <div className="message-thinking">
          <div className="thinking-dots">
            <span></span>
            <span></span>
            <span></span>
          </div>
          Thinking...
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
