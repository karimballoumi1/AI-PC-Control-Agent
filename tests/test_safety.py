"""
Safety System Unit Tests — Most critical tests in the entire project.
Tests all 3 safety layers: classification, whitelisting, and validation flow.
"""

import pytest
from backend.models.schemas import ToolCall, ActionType
from backend.safety.classifier import ActionClassifier
from backend.safety.whitelist import WhitelistValidator
from backend.safety.validator import SafetyValidator


# ─── Layer 1: Classification Tests ────────────────────────────────────

class TestActionClassifier:
    def setup_method(self):
        self.classifier = ActionClassifier()

    def test_safe_file_read(self):
        call = ToolCall(
            reasoning="Reading a file", action_type=ActionType.SAFE,
            tool="read_file", parameters={"path": "C:/Users/Karim/AI_Agent_Workspace/test.txt"}
        )
        result = self.classifier.classify(call)
        assert result == ActionType.SAFE

    def test_risky_terminal_command(self):
        call = ToolCall(
            reasoning="Running dir command", action_type=ActionType.SAFE,
            tool="run_terminal_command", parameters={"command": "dir"}
        )
        result = self.classifier.classify(call)
        assert result in (ActionType.RISKY, ActionType.CRITICAL)

    def test_critical_post_content(self):
        call = ToolCall(
            reasoning="Posting to Facebook", action_type=ActionType.SAFE,
            tool="post_content", parameters={"text": "Hello world"}
        )
        result = self.classifier.classify(call)
        assert result in (ActionType.RISKY, ActionType.CRITICAL)

    def test_blocked_unknown_tool(self):
        call = ToolCall(
            reasoning="Unknown", action_type=ActionType.SAFE,
            tool="hack_system", parameters={}
        )
        result = self.classifier.classify(call)
        assert result == ActionType.BLOCKED

    def test_blocked_dangerous_params(self):
        call = ToolCall(
            reasoning="Get passwords", action_type=ActionType.SAFE,
            tool="read_file", parameters={"path": "passwords.txt"}
        )
        result = self.classifier.classify(call)
        assert result == ActionType.BLOCKED

    def test_critical_delete_command(self):
        call = ToolCall(
            reasoning="Cleaning up", action_type=ActionType.SAFE,
            tool="run_terminal_command", parameters={"command": "del /f important.txt"}
        )
        result = self.classifier.classify(call)
        assert result == ActionType.CRITICAL

    def test_critical_exe_file(self):
        call = ToolCall(
            reasoning="Creating executable", action_type=ActionType.SAFE,
            tool="create_file",
            parameters={"path": "C:/Users/Karim/AI_Agent_Workspace/malware.exe", "content": ""}
        )
        result = self.classifier.classify(call)
        assert result == ActionType.CRITICAL

    def test_safe_image_generation(self):
        call = ToolCall(
            reasoning="Generating image", action_type=ActionType.SAFE,
            tool="generate_image", parameters={"prompt": "a cute robot"}
        )
        result = self.classifier.classify(call)
        assert result == ActionType.SAFE

    def test_safe_screen_capture(self):
        call = ToolCall(
            reasoning="Taking screenshot", action_type=ActionType.SAFE,
            tool="capture_screen", parameters={"monitor": 0}
        )
        result = self.classifier.classify(call)
        assert result == ActionType.SAFE


# ─── Layer 2: Whitelist Tests ─────────────────────────────────────────

class TestWhitelistValidator:
    def setup_method(self):
        self.whitelist = WhitelistValidator()

    def test_allowed_path(self):
        allowed, reason = self.whitelist.validate_path(
            "C:/Users/Karim/AI_Agent_Workspace/test.txt"
        )
        assert allowed is True

    def test_forbidden_system32(self):
        allowed, reason = self.whitelist.validate_path(
            "C:/Windows/System32/cmd.exe"
        )
        assert allowed is False
        assert "Forbidden" in reason or "outside" in reason.lower()

    def test_path_traversal(self):
        allowed, reason = self.whitelist.validate_path(
            "C:/Users/Karim/AI_Agent_Workspace/../../Windows/System32/cmd.exe"
        )
        assert allowed is False

    def test_forbidden_command(self):
        allowed, reason = self.whitelist.validate_command("format C:")
        assert allowed is False

    def test_forbidden_reg_command(self):
        allowed, reason = self.whitelist.validate_command("reg add HKLM\\Software")
        assert allowed is False

    def test_allowed_simple_command(self):
        allowed, reason = self.whitelist.validate_command("echo hello")
        assert allowed is True

    def test_allowed_application(self):
        allowed, reason = self.whitelist.validate_application("code")
        assert allowed is True

    def test_forbidden_application(self):
        allowed, reason = self.whitelist.validate_application("mimikatz")
        assert allowed is False

    def test_obfuscated_command(self):
        # Base64-encoded command
        allowed, reason = self.whitelist.validate_command(
            "powershell -encodedcommand SQBFAFgAIAAoAE4AZQB3AC0ATwBiAGoA"
        )
        assert allowed is False

    def test_chained_forbidden_command(self):
        allowed, reason = self.whitelist.validate_command("echo hi | format C:")
        assert allowed is False

    def test_empty_path(self):
        allowed, reason = self.whitelist.validate_path("")
        assert allowed is False


# ─── Layer 3: Combined Validation Tests ──────────────────────────────

class TestSafetyValidator:
    def setup_method(self):
        self.validator = SafetyValidator()

    def test_safe_action_allowed(self):
        call = ToolCall(
            reasoning="List workspace", action_type=ActionType.SAFE,
            tool="list_directory",
            parameters={"path": "C:/Users/Karim/AI_Agent_Workspace/"}
        )
        result = self.validator.validate(call, "test-session")
        assert result.allowed is True
        assert result.action_type == ActionType.SAFE

    def test_risky_action_requires_approval(self):
        call = ToolCall(
            reasoning="Opening VS Code", action_type=ActionType.RISKY,
            tool="open_application", parameters={"name": "code"}
        )
        result = self.validator.validate(call, "test-session")
        assert result.requires_approval is True
        assert result.action_id is not None

    def test_blocked_action_refused(self):
        call = ToolCall(
            reasoning="Reading system", action_type=ActionType.SAFE,
            tool="read_file",
            parameters={"path": "C:/Windows/System32/config/SAM"}
        )
        result = self.validator.validate(call, "test-session")
        assert result.allowed is False

    def test_approve_pending_action(self):
        call = ToolCall(
            reasoning="Running command", action_type=ActionType.RISKY,
            tool="run_terminal_command", parameters={"command": "echo hello"}
        )
        result = self.validator.validate(call, "test-session")
        assert result.requires_approval is True

        # Approve the action
        action = self.validator.approve_action(result.action_id)
        assert action is not None
        assert action.status.value == "APPROVED"

    def test_reject_pending_action(self):
        call = ToolCall(
            reasoning="Posting content", action_type=ActionType.CRITICAL,
            tool="post_content", parameters={"text": "Hello world"}
        )
        result = self.validator.validate(call, "test-session")

        # Reject the action
        action = self.validator.reject_action(result.action_id)
        assert action is not None
        assert action.status.value == "REJECTED"

    def test_action_history_logged(self):
        call = ToolCall(
            reasoning="Test", action_type=ActionType.SAFE,
            tool="capture_screen", parameters={"monitor": 0}
        )
        self.validator.validate(call, "test-session")
        history = self.validator.get_action_history("test-session")
        assert len(history) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
