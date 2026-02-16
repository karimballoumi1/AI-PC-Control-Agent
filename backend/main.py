"""
FastAPI Application — Main API gateway for the autonomous AI agent.
Provides REST + WebSocket endpoints for chat, voice, actions, and system status.
"""

import time
import uuid
from contextlib import asynccontextmanager
from typing import Optional

import structlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import sys
import asyncio
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from backend.config import WORKSPACE_DIR
from backend.utils.logger import setup_logging
from backend.models.schemas import (
    ChatRequest, ChatResponse, ApprovalRequest, ApprovalResponse,
    VoiceRequest, VoiceResponse, SystemStatus, ActionStatus,
)
from backend.models.ollama_client import ollama_client
from backend.agent.graph import run_agent
from backend.safety.validator import safety_validator
from backend.memory.store import memory_store
from backend.tools.registry import tool_registry

# Import tool registration functions
from backend.tools.file_tools import register_file_tools
from backend.tools.system_tools import register_system_tools
from backend.tools.browser_tools import register_browser_tools
from backend.tools.screen_tools import register_screen_tools
from backend.tools.image_tools import register_image_tools
from backend.tools.voice_tools import register_voice_tools

logger = structlog.get_logger(__name__)

# ─── Application Start Time ──────────────────────────────────────────
_start_time = time.time()


# ─── Lifespan ─────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    # ── Startup ──
    setup_logging()
    logger.info("🚀 Starting AI Agent Server...")

    # Register all tools
    register_file_tools(tool_registry)
    register_system_tools(tool_registry)
    register_browser_tools(tool_registry)
    register_screen_tools(tool_registry)
    register_image_tools(tool_registry)
    register_voice_tools(tool_registry)

    # Pre-initialize browser to avoid asyncio loop issues on Windows
    try:
        from backend.tools.browser_tools import init_browser
        await init_browser()
    except Exception as e:
        logger.error("browser_init_failed", error=repr(e), exc_info=True)

    tool_count = len(tool_registry.list_tools())
    logger.info(f"📦 Registered {tool_count} tools")

    # Check Ollama connection
    connected = await ollama_client.check_connection()
    if connected:
        logger.info("✅ Ollama connected")
    else:
        logger.warning("⚠️ Ollama not connected — agent will fail on LLM calls")

    logger.info("🟢 AI Agent Server ready")

    yield

    # ── Shutdown ──
    logger.info("🔴 Shutting down AI Agent Server...")
    await ollama_client.close()

    # Close browser if open
    try:
        from backend.tools.browser_tools import close_browser
        await close_browser()
    except Exception:
        pass

    logger.info("Server stopped")


# ─── FastAPI App ──────────────────────────────────────────────────────

app = FastAPI(
    title="AI PC Control Agent",
    description="Autonomous AI assistant for PC control with safety constraints",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── REST Endpoints ──────────────────────────────────────────────────

@app.get("/")
async def root():
    """Root endpoint — Redirects or welcome message."""
    return {
        "message": "🤖 AI PC Control Agent API is running",
        "version": "1.0.0",
        "docs": "/docs",
        "frontend": "http://localhost:5173",
        "status": "/api/status"
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint — processes user messages through the agent graph.
    """
    session_id = request.session_id or str(uuid.uuid4())

    logger.info("chat_request", session_id=session_id, message=request.message[:100])

    # Run the agent
    result = await run_agent(session_id=session_id, user_message=request.message)

    # Build response
    response = ChatResponse(
        session_id=session_id,
        response=result.get("response", "I'm not sure how to help with that."),
        requires_approval=result.get("requires_approval", False),
        pending_action_id=result.get("pending_action_id"),
    )

    return response


@app.post("/api/approve", response_model=ApprovalResponse)
async def approve_action(request: ApprovalRequest):
    """
    Approve or reject a pending action.
    """
    if request.approved:
        action_log = safety_validator.approve_action(request.action_id)
        if not action_log:
            raise HTTPException(404, "Action not found or already processed")

        # Execute the approved action
        result = await tool_registry.execute(
            action_log.tool_call.tool,
            action_log.tool_call.parameters,
        )

        # Update memory
        session = memory_store.get_session(request.session_id)
        if session:
            session.add_action({
                "tool": action_log.tool_call.tool,
                "approved": True,
                "result": result.model_dump(),
            })

        return ApprovalResponse(
            action_id=request.action_id,
            status=ActionStatus.EXECUTED if result.success else ActionStatus.FAILED,
            result=result,
        )
    else:
        action_log = safety_validator.reject_action(request.action_id)
        if not action_log:
            raise HTTPException(404, "Action not found or already processed")

        return ApprovalResponse(
            action_id=request.action_id,
            status=ActionStatus.REJECTED,
        )


@app.post("/api/voice", response_model=VoiceResponse)
async def voice_interaction(request: VoiceRequest):
    """
    Voice interaction endpoint — STT → Chat → TTS pipeline.
    """
    from backend.tools.voice_tools import speech_to_text, text_to_speech

    # Step 1: Convert speech to text (if audio provided)
    if request.audio_data:
        stt_result = speech_to_text(audio_data=request.audio_data)
        text = stt_result["text"]
    elif request.text:
        text = request.text
    else:
        raise HTTPException(400, "Provide audio_data or text")

    # Step 2: Process through chat
    chat_req = ChatRequest(message=text)
    chat_resp = await chat(chat_req)

    # Step 3: Convert response to speech
    tts_result = text_to_speech(text=chat_resp.response)

    return VoiceResponse(
        text=text,
        chat_response=chat_resp,
    )


@app.get("/api/status", response_model=SystemStatus)
async def system_status():
    """Get current system status."""
    connected = await ollama_client.check_connection()

    return SystemStatus(
        ollama_connected=connected,
        model_loaded=connected,
        active_sessions=memory_store.active_session_count,
        pending_approvals=len(safety_validator.get_pending_approvals()),
        total_actions_executed=len(safety_validator.action_history),
        uptime_seconds=round(time.time() - _start_time, 1),
    )


@app.get("/api/tools")
async def list_tools():
    """List all available tools."""
    return {"tools": tool_registry.list_tools()}


@app.get("/api/history/{session_id}")
async def get_history(session_id: str):
    """Get conversation history for a session."""
    session = memory_store.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    return {
        "session": session.to_dict(),
        "conversation": session.conversation,
        "actions": session.action_history,
    }


@app.get("/api/actions")
async def get_actions(session_id: Optional[str] = None):
    """Get action history (audit log)."""
    actions = safety_validator.get_action_history(session_id)
    return {
        "actions": [a.model_dump() for a in actions],
        "total": len(actions),
    }


@app.get("/api/pending")
async def get_pending():
    """Get actions awaiting approval."""
    pending = safety_validator.get_pending_approvals()
    return {
        "pending": [a.model_dump() for a in pending],
        "total": len(pending),
    }


# ─── WebSocket ────────────────────────────────────────────────────────

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time chat.
    Supports streaming responses and live status updates.
    """
    await websocket.accept()
    logger.info("websocket_connected", session_id=session_id)

    try:
        while True:
            # Receive message
            data = await websocket.receive_json()
            message = data.get("message", "")

            if not message:
                await websocket.send_json({"type": "error", "message": "Empty message"})
                continue

            # Send "thinking" status
            await websocket.send_json({
                "type": "status",
                "status": "thinking",
                "message": "Processing your request...",
            })

            # Run agent
            result = await run_agent(session_id=session_id, user_message=message)

            # Send response
            await websocket.send_json({
                "type": "response",
                "session_id": session_id,
                "response": result.get("response", ""),
                "requires_approval": result.get("requires_approval", False),
                "pending_action_id": result.get("pending_action_id"),
                "tool_used": result.get("current_plan", {}).get("tool"),
            })

    except WebSocketDisconnect:
        logger.info("websocket_disconnected", session_id=session_id)
    except Exception as e:
        logger.error("websocket_error", error=str(e))
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
