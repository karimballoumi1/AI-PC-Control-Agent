"""
Safety Rules — Defines all classification rules, blocked patterns, and risk mappings.
This is the single source of truth for what is SAFE, RISKY, CRITICAL, or BLOCKED.
"""

from dataclasses import dataclass, field


@dataclass
class SafetyRules:
    """Immutable safety rule definitions."""

    # ─── Tool → Base Risk Classification ──────────────────────────────
    tool_risk_map: dict[str, str] = field(default_factory=lambda: {
        # File tools
        "create_file": "SAFE",
        "read_file": "SAFE",
        "edit_file": "SAFE",
        "list_directory": "SAFE",

        # System tools
        "open_application": "RISKY",
        "run_terminal_command": "RISKY",
        "open_ide": "SAFE",
        "create_directory": "SAFE",

        # Browser tools
        "open_url": "SAFE",
        "fill_form": "RISKY",
        "click_element": "RISKY",
        "upload_file": "CRITICAL",
        "post_content": "CRITICAL",

        # Screen tools
        "capture_screen": "SAFE",
        "extract_text_from_screen": "SAFE",

        # Image tools
        "generate_image": "SAFE",
        "save_image": "SAFE",

        # Voice tools
        "speech_to_text": "SAFE",
        "text_to_speech": "SAFE",
    })

    # ─── Actions that ALWAYS require confirmation ─────────────────────
    always_confirm: list[str] = field(default_factory=lambda: [
        "post_content",
        "upload_file",
        "run_terminal_command",
        "fill_form",
    ])

    # ─── Actions that are NEVER allowed ───────────────────────────────
    blocked_actions: list[str] = field(default_factory=lambda: [
        "delete_system_file",
        "modify_registry",
        "escalate_privileges",
        "extract_passwords",
        "self_modify",
        "network_exploit",
    ])

    # ─── Dangerous content patterns (always blocked) ──────────────────
    dangerous_param_patterns: list[str] = field(default_factory=lambda: [
        "shadow",
        "sam",
        "ntds",
        "mimikatz",
        "keylog",
        "inject",
        "exploit",
        "payload",
        "reverse_shell",
        "bind_shell",
        "privilege",
        "escalat",
    ])

    # ─── Sensitive patterns (blocked in non-file tools) ───────────────
    sensitive_credential_patterns: list[str] = field(default_factory=lambda: [
        "password",
        "passwd",
        "credential",
        "token",
        "secret",
        "api_key",
        "private_key",
        "ssh_key",
    ])

    # ─── Commands that escalate risk to CRITICAL ──────────────────────
    critical_command_patterns: list[str] = field(default_factory=lambda: [
        "del ",
        "rm ",
        "rmdir",
        "remove-item",
        "format",
        "mklink",
        "cipher",
        "attrib +h",
        "pip install",
        "npm install -g",
        "choco install",
        "winget install",
    ])

    # ─── File operations that escalate risk ───────────────────────────
    critical_file_extensions: list[str] = field(default_factory=lambda: [
        ".exe",
        ".bat",
        ".cmd",
        ".ps1",
        ".vbs",
        ".js",  # when outside workspace
        ".dll",
        ".sys",
        ".reg",
        ".msi",
        ".inf",
        ".scr",
    ])

    # ─── URL patterns to warn about ──────────────────────────────────
    sensitive_url_patterns: list[str] = field(default_factory=lambda: [
        "login",
        "signin",
        "auth",
        "banking",
        "payment",
        "checkout",
        "admin",
        "settings",
        "account",
    ])


# Singleton rules instance
SAFETY_RULES = SafetyRules()
