"""
Memory Store — In-memory conversation and action history management.
Supports multiple sessions with automatic cleanup.
"""

import uuid
from datetime import datetime
from typing import Optional

import structlog

from backend.config import MAX_CONVERSATION_TURNS, MEMORY_COMPRESSION_THRESHOLD

logger = structlog.get_logger(__name__)


class SessionMemory:
    """Memory for a single conversation session."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.created_at = datetime.utcnow()
        self.conversation: list[dict[str, str]] = []
        self.action_history: list[dict] = []
        self.working_directory: str = "C:/Users/Karim/AI_Agent_Workspace/"
        self.active_project: Optional[str] = None
        self.compressed_summary: Optional[str] = None
        self.turn_count: int = 0

    def add_user_message(self, message: str):
        """Add a user message to history."""
        self.conversation.append({
            "role": "user",
            "content": message,
            "timestamp": datetime.utcnow().isoformat(),
        })
        self.turn_count += 1

    def add_assistant_message(self, message: str):
        """Add an assistant message to history."""
        self.conversation.append({
            "role": "assistant",
            "content": message,
            "timestamp": datetime.utcnow().isoformat(),
        })

    def add_action(self, action: dict):
        """Log an executed action."""
        self.action_history.append({
            **action,
            "timestamp": datetime.utcnow().isoformat(),
        })

    def get_recent_history(self, max_turns: int = 10) -> list[dict[str, str]]:
        """Get recent conversation history for context window."""
        # If we have a compressed summary, prepend it
        messages = []
        if self.compressed_summary:
            messages.append({
                "role": "system",
                "content": f"Previous conversation summary: {self.compressed_summary}",
            })

        # Get last N messages
        recent = self.conversation[-(max_turns * 2):]
        messages.extend(recent)

        return messages

    def get_history_text(self) -> str:
        """Get conversation history as formatted text (for prompts)."""
        lines = []
        for msg in self.get_recent_history():
            role = msg["role"].upper()
            content = msg["content"][:200]  # Truncate for prompt efficiency
            lines.append(f"{role}: {content}")
        return "\n".join(lines) if lines else "No previous conversation."

    def needs_compression(self) -> bool:
        """Check if conversation history should be compressed."""
        return self.turn_count >= MEMORY_COMPRESSION_THRESHOLD

    def set_compression(self, summary: str):
        """Apply compression — keep summary, trim old messages."""
        self.compressed_summary = summary
        # Keep only last 4 messages after compression
        self.conversation = self.conversation[-4:]
        logger.info(
            "memory_compressed",
            session_id=self.session_id,
            summary_length=len(summary),
        )

    def to_dict(self) -> dict:
        """Serialize session memory."""
        return {
            "session_id": self.session_id,
            "created_at": self.created_at.isoformat(),
            "turn_count": self.turn_count,
            "conversation_length": len(self.conversation),
            "action_count": len(self.action_history),
            "working_directory": self.working_directory,
            "active_project": self.active_project,
            "has_summary": self.compressed_summary is not None,
        }


class MemoryStore:
    """
    Central memory store managing multiple conversation sessions.
    """

    def __init__(self):
        self._sessions: dict[str, SessionMemory] = {}
        self._max_sessions = 50

    def get_or_create_session(self, session_id: Optional[str] = None) -> SessionMemory:
        """Get an existing session or create a new one."""
        if session_id and session_id in self._sessions:
            return self._sessions[session_id]

        # Create new session
        new_id = session_id or str(uuid.uuid4())
        session = SessionMemory(new_id)
        self._sessions[new_id] = session

        # Cleanup old sessions if too many
        if len(self._sessions) > self._max_sessions:
            self._cleanup_old_sessions()

        logger.info("session_created", session_id=new_id)
        return session

    def get_session(self, session_id: str) -> Optional[SessionMemory]:
        """Get a session by ID."""
        return self._sessions.get(session_id)

    def list_sessions(self) -> list[dict]:
        """List all active sessions."""
        return [s.to_dict() for s in self._sessions.values()]

    def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        if session_id in self._sessions:
            del self._sessions[session_id]
            logger.info("session_deleted", session_id=session_id)
            return True
        return False

    def _cleanup_old_sessions(self):
        """Remove oldest sessions when limit is exceeded."""
        sessions = sorted(
            self._sessions.items(),
            key=lambda x: x[1].created_at,
        )
        # Remove oldest 10
        for sid, _ in sessions[:10]:
            del self._sessions[sid]
        logger.info("sessions_cleaned", removed=10)

    @property
    def active_session_count(self) -> int:
        return len(self._sessions)


# Singleton
memory_store = MemoryStore()
