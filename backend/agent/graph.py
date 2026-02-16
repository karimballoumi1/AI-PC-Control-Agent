"""
LangGraph Agent Workflow — Defines the state graph connecting all nodes.

Flow: Planner → Safety → Executor → Memory
                  ↕              ↕
            (blocked/approve)  (retry/error)
"""

from typing import Any, TypedDict, Optional
from langgraph.graph import StateGraph, END

import structlog

from backend.agent.nodes.planner import planner_node
from backend.agent.nodes.safety import safety_node
from backend.agent.nodes.executor import executor_node
from backend.agent.nodes.memory import memory_node

logger = structlog.get_logger(__name__)


# ─── State Schema ────────────────────────────────────────────────────

class AgentGraphState(TypedDict, total=False):
    """State passed between all nodes in the graph."""
    session_id: str
    user_message: str
    conversation_history: list[dict[str, str]]
    current_plan: Optional[dict[str, Any]]
    safety_result: Optional[dict[str, Any]]
    tool_result: Optional[dict[str, Any]]
    response: str
    requires_approval: bool
    pending_action_id: Optional[str]
    error: Optional[str]
    last_tool: Optional[str]
    step_count: int
    max_steps: int


# ─── Conditional Edges ───────────────────────────────────────────────

def should_execute(state: AgentGraphState) -> str:
    """
    After safety validation, decide whether to execute or stop.
    
    Routes:
    - "execute" → tool is safe, proceed
    - "await_approval" → needs user confirmation
    - "blocked" → action is blocked
    """
    safety = state.get("safety_result", {})

    if not safety.get("allowed", False):
        if state.get("requires_approval", False):
            return "await_approval"
        return "blocked"

    return "execute"


def after_execution(state: AgentGraphState) -> str:
    """
    After tool execution, decide next step.
    """
    # 1. Stop if max steps reached
    if state.get("step_count", 0) >= state.get("max_steps", 5):
        return "end"

    # 2. Stop if waiting for approval or blocked
    safety = state.get("safety_result", {})
    if state.get("requires_approval") or not safety.get("allowed", False):
        return "end"

    # 3. Stop if the tool call was "none" (conversational end)
    plan = state.get("current_plan", {})
    if plan.get("tool") == "none":
        return "end"

    return "memory"


# ─── Graph Builder ───────────────────────────────────────────────────

def build_agent_graph() -> StateGraph:
    """
    Build the LangGraph state graph.

    Graph structure:
    
    START → planner → safety → [execute|await_approval|blocked]
                                    ↓
                               executor → [memory|end]
                                              ↓
                                             END
    """
    graph = StateGraph(AgentGraphState)

    # Add nodes
    graph.add_node("planner", planner_node)
    graph.add_node("safety", safety_node)
    graph.add_node("executor", executor_node)
    graph.add_node("memory", memory_node)

    # Set entry point
    graph.set_entry_point("planner")

    # Planner → Safety (always)
    graph.add_edge("planner", "safety")

    # Safety → conditional routing
    graph.add_conditional_edges(
        "safety",
        should_execute,
        {
            "execute": "executor",
            "await_approval": "executor",  # executor handles approval message
            "blocked": "executor",         # executor handles blocked message
        },
    )

    # Executor → conditional routing
    graph.add_conditional_edges(
        "executor",
        after_execution,
        {
            "memory": "memory",
            "end": END,
        },
    )

    # Memory → Planner (loop for multi-step tasks)
    graph.add_edge("memory", "planner")

    return graph


# ─── Compiled Graph ──────────────────────────────────────────────────

_compiled_graph = None


def get_agent_graph():
    """Get the compiled agent graph (singleton)."""
    global _compiled_graph
    if _compiled_graph is None:
        graph = build_agent_graph()
        _compiled_graph = graph.compile()
        logger.info("agent_graph_compiled")
    return _compiled_graph


async def run_agent(
    session_id: str,
    user_message: str,
    max_steps: int = 10,
) -> dict[str, Any]:
    """
    Run the agent graph with a user message.
    Returns the final state with response and any pending approvals.
    """
    graph = get_agent_graph()

    initial_state: AgentGraphState = {
        "session_id": session_id,
        "user_message": user_message,
        "conversation_history": [],
        "current_plan": None,
        "safety_result": None,
        "tool_result": None,
        "response": "",
        "requires_approval": False,
        "pending_action_id": None,
        "error": None,
        "last_tool": None,
        "step_count": 0,
        "max_steps": max_steps,
    }

    logger.info("agent_run_start", session_id=session_id, message=user_message[:100])

    try:
        # Run the graph
        final_state = await graph.ainvoke(initial_state)

        logger.info(
            "agent_run_complete",
            session_id=session_id,
            steps=final_state.get("step_count", 0),
            has_approval=final_state.get("requires_approval", False),
        )

        return final_state

    except Exception as e:
        logger.error("agent_run_error", error=str(e))
        return {
            **initial_state,
            "response": f"❌ Agent error: {str(e)}",
            "error": str(e),
        }
