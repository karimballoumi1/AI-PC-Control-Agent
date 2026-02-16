"""
Tool Registry — Central dispatcher for all tool executions.
Maps tool names to handler functions and manages execution lifecycle.
"""

import time
import asyncio
from typing import Any, Callable, Optional

import structlog

from backend.models.schemas import ToolResult
from backend.config import EXECUTION_TIMEOUT

logger = structlog.get_logger(__name__)


class ToolRegistry:
    """
    Central registry for all available tools.
    Handles tool registration, validation, and execution with timeout.
    """

    def __init__(self):
        self._tools: dict[str, Callable] = {}
        self._tool_descriptions: dict[str, dict] = {}

    def register(
        self,
        name: str,
        handler: Callable,
        description: str = "",
        parameters: Optional[dict] = None,
    ):
        """Register a tool with its handler function."""
        self._tools[name] = handler
        self._tool_descriptions[name] = {
            "name": name,
            "description": description,
            "parameters": parameters or {},
        }
        logger.info("tool_registered", name=name)

    def get_tool(self, name: str) -> Optional[Callable]:
        """Get a tool handler by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[dict]:
        """List all registered tools with descriptions."""
        return list(self._tool_descriptions.values())

    def get_tool_definitions_for_prompt(self) -> str:
        """Generate tool definitions string for the LLM system prompt."""
        lines = []
        for name, info in self._tool_descriptions.items():
            params = info.get("parameters", {})
            param_str = ", ".join(
                f"{k}: {v}" for k, v in params.items()
            )
            lines.append(f"- {name}({param_str}): {info['description']}")
        return "\n".join(lines)

    async def execute(self, tool_name: str, parameters: dict[str, Any]) -> ToolResult:
        """
        Execute a tool with timeout protection.
        Returns a ToolResult with success status and result/error.
        """
        handler = self._tools.get(tool_name)
        if not handler:
            return ToolResult(
                tool=tool_name,
                success=False,
                error=f"Unknown tool: {tool_name}",
            )

        start = time.time()
        try:
            # Execute with timeout
            if asyncio.iscoroutinefunction(handler):
                result = await asyncio.wait_for(
                    handler(**parameters),
                    timeout=EXECUTION_TIMEOUT,
                )
            else:
                # Run sync functions in thread pool
                loop = asyncio.get_event_loop()
                result = await asyncio.wait_for(
                    loop.run_in_executor(None, lambda: handler(**parameters)),
                    timeout=EXECUTION_TIMEOUT,
                )

            elapsed_ms = (time.time() - start) * 1000
            logger.info(
                "tool_executed",
                tool=tool_name,
                elapsed_ms=round(elapsed_ms, 1),
                success=True,
            )

            return ToolResult(
                tool=tool_name,
                success=True,
                result=result,
                execution_time_ms=round(elapsed_ms, 1),
            )

        except asyncio.TimeoutError:
            elapsed_ms = (time.time() - start) * 1000
            logger.error("tool_timeout", tool=tool_name, timeout=EXECUTION_TIMEOUT)
            return ToolResult(
                tool=tool_name,
                success=False,
                error=f"Tool execution timed out after {EXECUTION_TIMEOUT}s",
                execution_time_ms=round(elapsed_ms, 1),
            )

        except Exception as e:
            elapsed_ms = (time.time() - start) * 1000
            logger.error("tool_error", tool=tool_name, error=str(e))
            return ToolResult(
                tool=tool_name,
                success=False,
                error=str(e),
                execution_time_ms=round(elapsed_ms, 1),
            )


# Singleton
tool_registry = ToolRegistry()
