"""
Memory Node — Updates conversation history and handles memory compression.
Runs after tool execution to maintain agent state.
"""

from typing import Any

import structlog

from backend.memory.store import memory_store
from backend.memory.compressor import compress_conversation

logger = structlog.get_logger(__name__)


async def memory_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    LangGraph Node: Memory Manager

    Updates conversation history with the latest interaction.
    Compresses history when it exceeds the threshold.
    """
    session_id = state["session_id"]
    user_message = state["user_message"]
    response = state.get("response", "")

    session = memory_store.get_or_create_session(session_id)

    # Record user message (only once per turn)
    step_count = state.get("step_count", 0)
    if step_count == 0:
        session.add_user_message(user_message)

    # Record assistant response
    if response:
        session.add_assistant_message(response)

    # Record tool action if any
    plan = state.get("current_plan")
    tool_result = state.get("tool_result")
    if plan and plan.get("tool") != "none":
        session.add_action({
            "tool": plan.get("tool"),
            "parameters": plan.get("parameters"),
            "success": tool_result.get("success") if tool_result else False,
            "result_summary": str(tool_result.get("result", ""))[:200] if tool_result else None,
        })

    # Check if memory needs compression
    if session.needs_compression():
        logger.info("compressing_memory", session_id=session_id)
        try:
            summary = await compress_conversation(session.conversation)
            session.set_compression(summary)
        except Exception as e:
            logger.error("compression_failed", error=str(e))

    # Update step count
    step_count = state.get("step_count", 0) + 1

    logger.info(
        "memory_updated",
        session_id=session_id,
        turn_count=session.turn_count,
        step_count=step_count,
    )

    return {
        **state,
        "step_count": step_count,
        "conversation_history": [
            {"role": m["role"], "content": m["content"]}
            for m in session.get_recent_history()
        ],
    }
