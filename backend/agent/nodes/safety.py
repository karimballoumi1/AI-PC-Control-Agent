"""
Safety Node — Validates planned actions through the 3-layer safety system.
Determines if execution can proceed, needs approval, or must be blocked.
"""

from typing import Any

import structlog

from backend.models.schemas import ToolCall, ActionType
from backend.safety.validator import safety_validator

logger = structlog.get_logger(__name__)


async def safety_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    LangGraph Node: Safety Validator
    
    Takes the planned tool call and runs it through the 3-layer safety system.
    Sets requires_approval flag if human confirmation is needed.
    """
    plan = state.get("current_plan")
    session_id = state["session_id"]

    if not plan:
        logger.warning("no_plan_to_validate")
        return {
            **state,
            "safety_result": {
                "allowed": False,
                "reason": "No action plan to validate",
            },
        }

    # Skip validation for "none" tool (conversational responses)
    if plan.get("tool") == "none":
        return {
            **state,
            "safety_result": {
                "allowed": True,
                "action_type": "SAFE",
                "requires_approval": False,
                "reason": "Conversational response — no tool execution needed.",
            },
        }

    # Build ToolCall from plan
    try:
        tool_call = ToolCall(
            reasoning=plan.get("reasoning", ""),
            action_type=ActionType(plan.get("action_type", "SAFE")),
            tool=plan["tool"],
            parameters=plan.get("parameters", {}),
        )
    except Exception as e:
        logger.error("invalid_tool_call", error=str(e))
        return {
            **state,
            "safety_result": {
                "allowed": False,
                "reason": f"Invalid tool call format: {e}",
            },
        }

    # Run 3-layer safety validation
    validation = safety_validator.validate(tool_call, session_id)

    logger.info(
        "safety_validation_complete",
        tool=tool_call.tool,
        allowed=validation.allowed,
        action_type=validation.action_type.value,
        requires_approval=validation.requires_approval,
    )

    return {
        **state,
        "safety_result": validation.to_dict(),
        "requires_approval": validation.requires_approval,
        "pending_action_id": validation.action_id,
    }
