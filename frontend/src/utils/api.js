const API_BASE = '/api';
const WS_BASE = `ws://${window.location.hostname}:8000/ws`;

export async function sendMessage(message, sessionId = null) {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function approveAction(actionId, approved, sessionId) {
  const res = await fetch(`${API_BASE}/approve`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action_id: actionId, approved, session_id: sessionId }),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getStatus() {
  const res = await fetch(`${API_BASE}/status`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getTools() {
  const res = await fetch(`${API_BASE}/tools`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getHistory(sessionId) {
  const res = await fetch(`${API_BASE}/history/${sessionId}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getActions(sessionId = null) {
  const url = sessionId ? `${API_BASE}/actions?session_id=${sessionId}` : `${API_BASE}/actions`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export async function getPending() {
  const res = await fetch(`${API_BASE}/pending`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

export function createWebSocket(sessionId) {
  return new WebSocket(`${WS_BASE}/${sessionId}`);
}
