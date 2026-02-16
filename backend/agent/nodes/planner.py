"""
Planner Node — Takes user input and generates a structured tool call plan.
Uses the LLM to analyze the request and decide which tool to use.
"""

import json
from typing import Any

import structlog

from backend.models.ollama_client import ollama_client
from backend.models.schemas import ToolCall, ActionType
from backend.agent.prompts import SYSTEM_PROMPT, PLANNING_PROMPT, ERROR_RECOVERY_PROMPT
from backend.tools.registry import tool_registry
from backend.memory.store import memory_store

logger = structlog.get_logger(__name__)


async def planner_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    LangGraph Node: Planner
    
    Takes the user message and conversation history,
    generates a structured tool call using the LLM.
    """
    session_id = state["session_id"]
    user_message = state["user_message"]

    logger.info("planner_start", session_id=session_id, message=user_message[:100])

    # Get session memory
    session = memory_store.get_or_create_session(session_id)

    # Build tool definitions for prompt
    tool_defs = tool_registry.get_tool_definitions_for_prompt()

    # Build system prompt with tools
    system_prompt = SYSTEM_PROMPT.replace("{tool_definitions}", tool_defs)

    # Build planning prompt with context
    planning_prompt = PLANNING_PROMPT.format(
        history=session.get_history_text(),
        cwd=session.working_directory,
        project=session.active_project or "None",
        user_message=user_message,
    )

    # Check if this is an error recovery
    if state.get("error"):
        planning_prompt = ERROR_RECOVERY_PROMPT.format(
            tool=state.get("last_tool", "unknown"),
            error=state["error"],
            user_message=user_message,
        )

    try:
        # Call LLM
        messages = [
            {"role": "system", "content": system_prompt},
        ]

        # Add recent conversation for context
        for msg in session.get_recent_history(max_turns=5):
            messages.append({
                "role": msg["role"],
                "content": msg["content"][:500],  # Truncate for efficiency
            })

        messages.append({"role": "user", "content": planning_prompt})

        result = await ollama_client.chat(messages=messages, format_json=True)

        # Parse the tool call
        tool_call = _parse_tool_call(result)

        logger.info(
            "plan_generated",
            tool=tool_call.tool,
            action_type=tool_call.action_type.value,
        )

        # Skip execution for conversational responses
        if tool_call.tool == "none":
            return {
                **state,
                "response": tool_call.response or tool_call.reasoning or "I'm here to help!",
                "tool_result": None,
                "current_plan": tool_call.model_dump(), # Still store the plan
                "error": None,
            }

        return {
            **state,
            "current_plan": tool_call.model_dump(),
            "error": None,
        }

    except Exception as e:
        logger.error("planner_error", error=str(e))
        return {
            **state,
            "current_plan": {
                "reasoning": f"I encountered an error while planning: {str(e)}",
                "action_type": "SAFE",
                "tool": "none",
                "parameters": {},
            },
            "error": str(e),
        }


def _parse_tool_call(result: dict) -> ToolCall:
    """Parse LLM output into a structured ToolCall."""
    try:
        # Validate required fields
        reasoning = result.get("reasoning", "No reasoning provided")
        tool = result.get("tool", "none")
        parameters = result.get("parameters", {})

        # Normalize action type
        action_type_str = result.get("action_type", "SAFE").upper()
        if action_type_str not in ("SAFE", "RISKY", "CRITICAL"):
            action_type_str = "SAFE"

        return ToolCall(
            reasoning=reasoning,
            response=result.get("response", ""),
            action_type=ActionType(action_type_str),
            tool=tool,
            parameters=parameters,
        )

    except Exception as e:
        logger.warning("parse_error", error=str(e), result=result)
        return ToolCall(
            reasoning=str(result.get("text", result.get("reasoning", "Could not parse response"))),
            action_type=ActionType.SAFE,
            tool="none",
            parameters={},
        )
