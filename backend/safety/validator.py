"""
Combined Safety Validator — Orchestrates all 3 safety layers.
Layer 1: Classification  →  Layer 2: Whitelist  →  Layer 3: Human Confirmation
"""

import uuid
from datetime import datetime
from typing import Any, Optional

import structlog

from backend.models.schemas import ActionType, ActionStatus, ToolCall, ActionLog
from backend.safety.classifier import action_classifier
from backend.safety.whitelist import whitelist_validator

logger = structlog.get_logger(__name__)


class SafetyValidationResult:
    """Result of the full safety validation pipeline."""

    def __init__(
        self,
        allowed: bool,
        action_type: ActionType,
        requires_approval: bool = False,
        reason: str = "",
        action_id: Optional[str] = None,
    ):
        self.allowed = allowed
        self.action_type = action_type
        self.requires_approval = requires_approval
        self.reason = reason
        self.action_id = action_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "action_type": self.action_type.value,
            "requires_approval": self.requires_approval,
            "reason": self.reason,
            "action_id": self.action_id,
        }


class SafetyValidator:
    """
    3-layer safety validator.
    Every tool call passes through all layers before execution.
    """

    def __init__(self):
        self.classifier = action_classifier
        self.whitelist = whitelist_validator
        self.pending_approvals: dict[str, ActionLog] = {}
        self.action_history: list[ActionLog] = []

    def validate(self, tool_call: ToolCall, session_id: str) -> SafetyValidationResult:
        """
        Run the full 3-layer safety validation pipeline.

        Layer 1: Classify the action risk level
        Layer 2: Validate against whitelists
        Layer 3: Determine if human confirmation is needed
        """
        logger.info(
            "safety_validation_start",
            tool=tool_call.tool,
            params=tool_call.parameters,
        )

        # ── Layer 1: Classification ──────────────────────────────────
        action_type = self.classifier.classify(tool_call)

        if action_type == ActionType.BLOCKED:
            self._log_action(tool_call, session_id, ActionStatus.REJECTED, validated_type=ActionType.BLOCKED)
            return SafetyValidationResult(
                allowed=False,
                action_type=ActionType.BLOCKED,
                reason="Action is blocked by safety rules.",
            )

        # ── Layer 2: Whitelist Validation ────────────────────────────
        whitelist_result = self._validate_whitelist(tool_call)
        if not whitelist_result[0]:
            self._log_action(tool_call, session_id, ActionStatus.REJECTED, validated_type=ActionType.BLOCKED)
            return SafetyValidationResult(
                allowed=False,
                action_type=ActionType.BLOCKED,
                reason=f"Whitelist violation: {whitelist_result[1]}",
            )

        # ── Layer 3: Human Confirmation ──────────────────────────────
        if action_type in (ActionType.RISKY, ActionType.CRITICAL):
            action_id = str(uuid.uuid4())
            action_log = self._log_action(
                tool_call, session_id, ActionStatus.PENDING, action_id, validated_type=action_type
            )
            self.pending_approvals[action_id] = action_log

            logger.info(
                "approval_required",
                action_id=action_id,
                action_type=action_type.value,
                tool=tool_call.tool,
            )

            return SafetyValidationResult(
                allowed=False,  # Not yet — pending approval
                action_type=action_type,
                requires_approval=True,
                reason=f"Action classified as {action_type.value}. User approval required.",
                action_id=action_id,
            )

        # ── SAFE: Allow immediate execution ──────────────────────────
        self._log_action(tool_call, session_id, ActionStatus.APPROVED, validated_type=ActionType.SAFE)
        return SafetyValidationResult(
            allowed=True,
            action_type=ActionType.SAFE,
            reason="Action is safe. Executing.",
        )

    def approve_action(self, action_id: str) -> Optional[ActionLog]:
        """Approve a pending action. Returns the action log if found."""
        if action_id in self.pending_approvals:
            action_log = self.pending_approvals.pop(action_id)
            action_log.status = ActionStatus.APPROVED
            action_log.approved_by = "user"
            logger.info("action_approved", action_id=action_id)
            return action_log
        logger.warning("approval_not_found", action_id=action_id)
        return None

    def reject_action(self, action_id: str) -> Optional[ActionLog]:
        """Reject a pending action."""
        if action_id in self.pending_approvals:
            action_log = self.pending_approvals.pop(action_id)
            action_log.status = ActionStatus.REJECTED
            logger.info("action_rejected", action_id=action_id)
            return action_log
        return None

    def get_pending_approvals(self) -> list[ActionLog]:
        """Get all actions waiting for approval."""
        return list(self.pending_approvals.values())

    def _validate_whitelist(self, tool_call: ToolCall) -> tuple[bool, str]:
        """Run whitelist checks based on tool type."""
        tool = tool_call.tool
        params = tool_call.parameters

        # Path-based tools
        if tool in ("create_file", "read_file", "edit_file", "list_directory", "save_image"):
            path = params.get("path", "")
            return self.whitelist.validate_path(path)

        # Command tools
        if tool == "run_terminal_command":
            command = params.get("command", "")
            return self.whitelist.validate_command(command)

        # Application tools
        if tool in ("open_application", "open_ide"):
            app = params.get("name", params.get("project_path", ""))
            if tool == "open_application":
                return self.whitelist.validate_application(app)
            # For open_ide, validate the project path
            return self.whitelist.validate_path(app)

        # Upload tool — validate the file path
        if tool == "upload_file":
            path = params.get("path", "")
            return self.whitelist.validate_path(path)

        # Other tools pass whitelist (classification handles risk)
        return True, "No whitelist check needed for this tool"

    def _log_action(
        self,
        tool_call: ToolCall,
        session_id: str,
        status: ActionStatus,
        action_id: Optional[str] = None,
        validated_type: Optional[ActionType] = None,
    ) -> ActionLog:
        """Log an action for audit trail."""
        # Use validated type if provided to ensure log consistency
        if validated_type:
            tool_call.action_type = validated_type

        log = ActionLog(
            id=action_id or str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            session_id=session_id,
            tool_call=tool_call,
            status=status,
        )
        self.action_history.append(log)

        logger.info(
            "action_logged",
            action_id=log.id,
            tool=tool_call.tool,
            status=status.value,
            action_type=tool_call.action_type.value,
        )
        return log

    def get_action_history(self, session_id: Optional[str] = None) -> list[ActionLog]:
        """Get action history, optionally filtered by session."""
        if session_id:
            return [a for a in self.action_history if a.session_id == session_id]
        return self.action_history


# Singleton
safety_validator = SafetyValidator()
