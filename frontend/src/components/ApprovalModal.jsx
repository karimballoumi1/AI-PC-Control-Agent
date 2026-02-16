import React from 'react';

export default function ApprovalModal({ action, onApprove, onReject }) {
  if (!action) return null;

  return (
    <div className="modal-overlay" id="approval-modal">
      <div className="modal">
        <div className="modal-title">
          <span>⚠️</span>
          <span>Action Requires Approval</span>
        </div>

        <div style={{
          padding: '8px 14px',
          background: 'var(--warning-glow)',
          border: '1px solid rgba(255, 165, 2, 0.3)',
          borderRadius: 'var(--radius-sm)',
          marginBottom: 'var(--space-md)',
          fontSize: '0.85rem',
          color: 'var(--warning)',
        }}>
          This action has been classified as potentially risky. Please review carefully before approving.
        </div>

        <div className="modal-body">
          <div className="modal-detail">
            <div className="modal-detail-label">Action ID</div>
            <div className="modal-detail-value">{action.actionId?.substring(0, 12)}...</div>
          </div>
          <div className="modal-detail">
            <div className="modal-detail-label">Details</div>
            <div className="modal-detail-value" style={{ whiteSpace: 'pre-wrap', fontFamily: 'var(--font-primary)', fontSize: '0.85rem' }}>
              {action.message?.substring(0, 500)}
            </div>
          </div>
        </div>

        <div className="modal-actions">
          <button
            className="btn btn-ghost"
            onClick={() => onReject(action.actionId)}
            id="reject-action-btn"
          >
            🚫 Reject
          </button>
          <button
            className="btn btn-success"
            onClick={() => onApprove(action.actionId)}
            id="approve-action-btn"
          >
            ✅ Approve & Execute
          </button>
        </div>
      </div>
    </div>
  );
}
