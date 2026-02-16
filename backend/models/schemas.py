"""
Pydantic schemas for request/response validation and structured tool calls.
"""

from __future__ import annotations
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime


# ─── Enums ────────────────────────────────────────────────────────────

class ActionType(str, Enum):
    SAFE = "SAFE"
    RISKY = "RISKY"
    CRITICAL = "CRITICAL"
    BLOCKED = "BLOCKED"


class ActionStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"


# ─── Tool Call Schemas ────────────────────────────────────────────────

class ToolCall(BaseModel):
    """Structured tool call emitted by the planner."""
    reasoning: str = Field(..., description="Internal reasoning before tool call")
    response: str = Field(default="", description="Optional direct response to the user")
    action_type: ActionType = Field(..., description="Safety classification")
    tool: str = Field(..., description="Tool name to execute")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Tool parameters")


class ToolResult(BaseModel):
    """Result from tool execution."""
    tool: str
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time_ms: float = 0.0


# ─── API Schemas ──────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    session_id: str
    response: str
    tool_calls: list[ToolCall] = []
    tool_results: list[ToolResult] = []
    requires_approval: bool = False
    pending_action_id: Optional[str] = None


class ApprovalRequest(BaseModel):
    action_id: str
    approved: bool
    session_id: str


class ApprovalResponse(BaseModel):
    action_id: str
    status: ActionStatus
    result: Optional[ToolResult] = None


class VoiceRequest(BaseModel):
    audio_data: Optional[str] = None  # base64 encoded
    text: Optional[str] = None


class VoiceResponse(BaseModel):
    text: str
    audio_data: Optional[str] = None  # base64 encoded TTS output
    chat_response: Optional[ChatResponse] = None


# ─── Action Log ───────────────────────────────────────────────────────

class ActionLog(BaseModel):
    id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    session_id: str
    tool_call: ToolCall
    status: ActionStatus = ActionStatus.PENDING
    result: Optional[ToolResult] = None
    approved_by: Optional[str] = None


# ─── Agent State (for LangGraph) ─────────────────────────────────────

class AgentState(BaseModel):
    """State object passed between LangGraph nodes."""
    session_id: str
    user_message: str
    conversation_history: list[dict[str, str]] = []
    current_plan: Optional[ToolCall] = None
    safety_result: Optional[dict[str, Any]] = None
    tool_result: Optional[ToolResult] = None
    response: str = ""
    requires_approval: bool = False
    pending_action_id: Optional[str] = None
    error: Optional[str] = None
    step_count: int = 0
    max_steps: int = 5


# ─── System Status ───────────────────────────────────────────────────

class SystemStatus(BaseModel):
    ollama_connected: bool = False
    model_loaded: bool = False
    active_sessions: int = 0
    pending_approvals: int = 0
    total_actions_executed: int = 0
    uptime_seconds: float = 0.0
