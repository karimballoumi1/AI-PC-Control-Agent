import { useState, useRef, useCallback } from 'react';
import { sendMessage } from '../utils/api.js';

export function useChat(sessionId) {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [pendingApproval, setPendingApproval] = useState(null);

  const send = useCallback(async (text) => {
    if (!text.trim() || isLoading) return;

    // Add user message
    const userMsg = { role: 'user', content: text, timestamp: new Date().toISOString() };
    setMessages(prev => [...prev, userMsg]);
    setIsLoading(true);

    try {
      const response = await sendMessage(text, sessionId);

      // Add assistant message
      const assistantMsg = {
        role: 'assistant',
        content: response.response,
        timestamp: new Date().toISOString(),
        requiresApproval: response.requires_approval,
        pendingActionId: response.pending_action_id,
      };
      setMessages(prev => [...prev, assistantMsg]);

      if (response.requires_approval) {
        setPendingApproval({
          actionId: response.pending_action_id,
          message: response.response,
        });
      }

      return response;
    } catch (error) {
      const errorMsg = {
        role: 'assistant',
        content: `❌ Error: ${error.message}. Make sure the backend is running.`,
        timestamp: new Date().toISOString(),
        isError: true,
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  }, [sessionId, isLoading]);

  const clearPendingApproval = useCallback(() => {
    setPendingApproval(null);
  }, []);

  return { messages, isLoading, send, pendingApproval, clearPendingApproval };
}
