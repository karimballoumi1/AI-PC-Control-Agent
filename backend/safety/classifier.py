"""
Layer 1: Action Classification
Classifies every tool call into SAFE, RISKY, CRITICAL, or BLOCKED.
Uses the tool name, parameters, and context to determine risk level.
"""

import structlog
from backend.safety.rules import SAFETY_RULES
from backend.models.schemas import ActionType, ToolCall

logger = structlog.get_logger(__name__)


class ActionClassifier:
    """Classifies tool calls by risk level based on safety rules."""

    def __init__(self):
        self.rules = SAFETY_RULES

    def classify(self, tool_call: ToolCall) -> ActionType:
        """
        Classify a tool call into SAFE, RISKY, CRITICAL, or BLOCKED.
        Risk can only escalate, never reduce.
        """
        tool_name = tool_call.tool
        params = tool_call.parameters

        # Step 1: Check if tool is known
        if tool_name not in self.rules.tool_risk_map:
            logger.warning("unknown_tool_blocked", tool=tool_name)
            return ActionType.BLOCKED

        # Step 2: Start with base risk level
        base_risk = self.rules.tool_risk_map[tool_name]
        current_risk = ActionType(base_risk)

        # Step 3: Check for blocked actions
        if tool_name in self.rules.blocked_actions:
            logger.warning("blocked_action", tool=tool_name)
            return ActionType.BLOCKED

        # Step 4: Check parameters for dangerous patterns (Global block)
        if self._has_dangerous_params(params):
            logger.warning("dangerous_params_detected", tool=tool_name)
            return ActionType.BLOCKED

        # Step 4b: Check for sensitive credentials ONLY in non-file tools
        if tool_name not in ("create_file", "edit_file", "save_image"):
            if self._has_sensitive_credentials(params):
                logger.warning("sensitive_credentials_in_non_file_tool", tool=tool_name)
                return ActionType.BLOCKED

        # Step 5: Escalate based on specific context
        escalated = self._check_contextual_escalation(tool_name, params, current_risk)

        # Step 6: Force confirmation for always-confirm tools
        if tool_name in self.rules.always_confirm:
            escalated = self._max_risk(escalated, ActionType.RISKY)

        logger.info(
            "action_classified",
            tool=tool_name,
            base_risk=base_risk,
            final_risk=escalated.value,
        )
        return escalated

    def _has_dangerous_params(self, params: dict) -> bool:
        """Check if any parameter values contain dangerous patterns."""
        params_str = str(params).lower()
        for pattern in self.rules.dangerous_param_patterns:
            if pattern in params_str:
                logger.warning("dangerous_pattern_found", pattern=pattern)
                return True
        return False

    def _has_sensitive_credentials(self, params: dict) -> bool:
        """Check if parameters contain sensitive credentials (keys, passwords)."""
        params_str = str(params).lower()
        for pattern in self.rules.sensitive_credential_patterns:
            if pattern in params_str:
                logger.warning("sensitive_credential_found", pattern=pattern)
                return True
        return False

    def _check_contextual_escalation(
        self, tool_name: str, params: dict, current_risk: ActionType
    ) -> ActionType:
        """Escalate risk based on specific tool + parameter combinations."""
        risk = current_risk

        # Terminal commands: check for critical patterns
        if tool_name == "run_terminal_command":
            command = str(params.get("command", "")).lower()
            for pattern in self.rules.critical_command_patterns:
                if pattern in command:
                    risk = self._max_risk(risk, ActionType.CRITICAL)
                    break

        # File operations: check file extensions
        if tool_name in ("create_file", "edit_file", "save_image"):
            path = str(params.get("path", "")).lower()
            for ext in self.rules.critical_file_extensions:
                if path.endswith(ext):
                    risk = self._max_risk(risk, ActionType.CRITICAL)
                    break

        # Browser: check for sensitive URLs
        if tool_name in ("open_url", "fill_form", "click_element"):
            url = str(params.get("url", params.get("selector", ""))).lower()
            for pattern in self.rules.sensitive_url_patterns:
                if pattern in url:
                    risk = self._max_risk(risk, ActionType.RISKY)
                    break

        return risk

    @staticmethod
    def _max_risk(a: ActionType, b: ActionType) -> ActionType:
        """Return the higher risk level."""
        order = {
            ActionType.SAFE: 0,
            ActionType.RISKY: 1,
            ActionType.CRITICAL: 2,
            ActionType.BLOCKED: 3,
        }
        return a if order[a] >= order[b] else b


# Singleton
action_classifier = ActionClassifier()
