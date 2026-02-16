"""
Executor Node — Executes approved tool calls through the tool registry.
Handles execution, error recovery, and result formatting.
"""

from typing import Any

import structlog

from backend.tools.registry import tool_registry
from backend.config import MAX_RETRIES

logger = structlog.get_logger(__name__)


async def executor_node(state: dict[str, Any]) -> dict[str, Any]:
    """
    LangGraph Node: Tool Executor

    Executes the planned tool call if safety validation passed.
    Supports single retry on failure.
    """
    plan = state.get("current_plan", {})
    safety = state.get("safety_result", {})

    # Check if execution is allowed
    if not safety.get("allowed", False):
        reason = safety.get("reason", "Action not allowed")
        requires_approval = state.get("requires_approval", False)

        if requires_approval:
            # Don't execute — waiting for user approval
            return {
                **state,
                "response": (
                    f"⚠️ This action requires your approval:\n\n"
                    f"**Tool:** {plan.get('tool')}\n"
                    f"**Risk Level:** {safety.get('action_type', 'UNKNOWN')}\n"
                    f"**Reasoning:** {plan.get('reasoning')}\n"
                    f"**Parameters:** {plan.get('parameters')}\n\n"
                    f"Please approve or reject this action."
                ),
            }
        else:
            # Blocked — refuse with explanation
            return {
                **state,
                "response": f"🚫 Action blocked: {reason}",
                "tool_result": None,
            }

    # Skip execution for conversational responses
    tool_name = plan.get("tool", "none")
    if tool_name == "none":
        return {
            **state,
            "response": plan.get("response") or plan.get("reasoning") or "I'm here to help!",
            "tool_result": None,
        }

    # Execute the tool
    parameters = plan.get("parameters", {})
    retries = 0

    while retries <= MAX_RETRIES:
        logger.info(
            "executing_tool",
            tool=tool_name,
            attempt=retries + 1,
            parameters=parameters,
        )

        result = await tool_registry.execute(tool_name, parameters)

        if result.success:
            logger.info(
                "tool_success",
                tool=tool_name,
                elapsed_ms=result.execution_time_ms,
            )

            return {
                **state,
                "tool_result": result.model_dump(),
                "response": _format_success_response(plan, result.model_dump()),
                "error": None,
            }
        else:
            logger.warning(
                "tool_failed",
                tool=tool_name,
                error=result.error,
                attempt=retries + 1,
            )
            retries += 1

            if retries > MAX_RETRIES:
                return {
                    **state,
                    "tool_result": result.model_dump(),
                    "response": (
                        f"❌ Tool `{tool_name}` failed after {MAX_RETRIES + 1} attempts.\n"
                        f"Error: {result.error}\n\n"
                        f"Would you like me to try a different approach?"
                    ),
                    "error": result.error,
                    "last_tool": tool_name,
                }

    # Should not reach here
    return state


def _format_success_response(plan: dict, result: dict) -> str:
    """Format a user-friendly success response."""
    tool = plan.get("tool", "unknown")
    reasoning = plan.get("reasoning", "")
    result_data = result.get("result", {})

    # Build response
    parts = [f"✅ **{tool}** executed successfully."]

    if reasoning:
        parts.append(f"\n💭 *{reasoning}*")

    # Tool-specific formatting
    if isinstance(result_data, dict):
        status = result_data.get("status", "")
        if status:
            parts.append(f"\n📋 Status: {status}")

        # File operations
        if "path" in result_data:
            parts.append(f"📁 Path: `{result_data['path']}`")
        if "content" in result_data:
            content = result_data["content"]
            if len(content) > 500:
                content = content[:500] + "\n... (truncated)"
            parts.append(f"\n```\n{content}\n```")

        # Directory listing
        if "entries" in result_data:
            entries = result_data["entries"]
            parts.append(f"\n📂 {result_data.get('total', len(entries))} items:")
            for entry in entries[:20]:
                icon = "📁" if entry.get("type") == "directory" else "📄"
                parts.append(f"  {icon} {entry['name']}")
            if len(entries) > 20:
                parts.append(f"  ... and {len(entries) - 20} more")

        # Command output
        if "stdout" in result_data:
            stdout = result_data["stdout"]
            if stdout:
                parts.append(f"\n📝 Output:\n```\n{stdout[:1000]}\n```")

        # Image generation
        if "generation_time_s" in result_data:
            parts.append(f"⏱️ Generated in {result_data['generation_time_s']}s")

        # Browser actions
        if "title" in result_data:
            parts.append(f"🌐 Page: {result_data['title']}")
        if "current_url" in result_data:
            parts.append(f"🔗 URL: {result_data['current_url']}")

    elapsed = result.get("execution_time_ms", 0)
    if elapsed:
        parts.append(f"\n⏱️ Completed in {elapsed}ms")

    return "\n".join(parts)
