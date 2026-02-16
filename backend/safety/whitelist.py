"""
Layer 2: Whitelisting
Validates filesystem paths and commands against allowed/forbidden lists.
All paths are normalized before checking to prevent traversal attacks.
"""

import os
import re
from pathlib import Path, PureWindowsPath

import structlog

from backend.config import (
    ALLOWED_DIRECTORIES,
    FORBIDDEN_PATHS,
    FORBIDDEN_PATH_PATTERNS,
    FORBIDDEN_COMMANDS,
    ALLOWED_APPLICATIONS,
)

logger = structlog.get_logger(__name__)


class WhitelistValidator:
    """Validates paths and commands against whitelists."""

    def __init__(self):
        self.allowed_dirs = [self._normalize(d) for d in ALLOWED_DIRECTORIES]
        self.forbidden_paths = [self._normalize(p) for p in FORBIDDEN_PATHS]
        self.forbidden_patterns = [p.lower() for p in FORBIDDEN_PATH_PATTERNS]
        self.forbidden_commands = [c.lower() for c in FORBIDDEN_COMMANDS]
        self.allowed_apps = [a.lower() for a in ALLOWED_APPLICATIONS]

    @staticmethod
    def _normalize(path_str: str) -> str:
        """Normalize a path for consistent comparison."""
        # Resolve to absolute, normalize separators
        try:
            p = Path(path_str).resolve()
            return str(p).replace("\\", "/").lower()
        except (OSError, ValueError):
            return path_str.replace("\\", "/").lower()

    def validate_path(self, path_str: str) -> tuple[bool, str]:
        """
        Validate a file/directory path.
        Returns (is_allowed, reason).
        """
        if not path_str:
            return False, "Empty path"

        normalized = self._normalize(path_str)

        # Check for path traversal attempts
        if ".." in path_str:
            logger.warning("path_traversal_attempt", path=path_str)
            return False, "Path traversal detected (..)"

        # Check against forbidden paths
        for forbidden in self.forbidden_paths:
            if normalized.startswith(forbidden):
                logger.warning("forbidden_path", path=path_str, match=forbidden)
                return False, f"Forbidden path: {forbidden}"

        # Check against forbidden patterns
        for pattern in self.forbidden_patterns:
            if pattern in normalized:
                logger.warning("forbidden_pattern", path=path_str, pattern=pattern)
                return False, f"Forbidden pattern in path: {pattern}"

        # Check against allowed directories
        is_allowed = any(normalized.startswith(d) for d in self.allowed_dirs)
        if not is_allowed:
            logger.warning(
                "path_outside_workspace",
                path=path_str,
                allowed=self.allowed_dirs,
            )
            return False, f"Path outside allowed workspace. Allowed: {self.allowed_dirs}"

        return True, "Path is within allowed workspace"

    def validate_command(self, command: str) -> tuple[bool, str]:
        """
        Validate a terminal command.
        Returns (is_allowed, reason).
        """
        if not command:
            return False, "Empty command"

        cmd_lower = command.lower().strip()

        # Check against forbidden commands
        for forbidden in self.forbidden_commands:
            if forbidden in cmd_lower:
                logger.warning("forbidden_command", command=command, match=forbidden)
                return False, f"Forbidden command pattern: {forbidden}"

        # Check for pipe/chain to forbidden commands
        parts = re.split(r'[|;&]', cmd_lower)
        for part in parts:
            part = part.strip()
            for forbidden in self.forbidden_commands:
                if part.startswith(forbidden):
                    logger.warning("forbidden_chained_command", command=command)
                    return False, f"Forbidden chained command: {forbidden}"

        # Check for encoded/obfuscated commands
        if self._is_obfuscated(cmd_lower):
            logger.warning("obfuscated_command", command=command)
            return False, "Potentially obfuscated command detected"

        return True, "Command is allowed"

    def validate_application(self, app_name: str) -> tuple[bool, str]:
        """
        Validate an application name.
        Returns (is_allowed, reason).
        """
        if not app_name:
            return False, "Empty application name"

        app_lower = app_name.lower().strip()

        if app_lower in self.allowed_apps:
            return True, f"Application '{app_name}' is in the whitelist"

        # Check partial match (e.g., "code.exe" matches "code")
        for allowed in self.allowed_apps:
            if app_lower.startswith(allowed) or allowed in app_lower:
                return True, f"Application '{app_name}' matches whitelisted '{allowed}'"

        logger.warning("unknown_application", app=app_name)
        return False, f"Application '{app_name}' is not in the whitelist"

    @staticmethod
    def _is_obfuscated(command: str) -> bool:
        """Detect potentially obfuscated commands."""
        # Check for base64-like patterns
        if re.search(r'[A-Za-z0-9+/]{40,}={0,2}', command):
            return True
        # Check for hex encoding
        if re.search(r'\\x[0-9a-f]{2}', command):
            return True
        # Check for URL encoding
        if re.search(r'%[0-9a-f]{2}', command):
            return True
        # Check for backtick obfuscation (PowerShell)
        if command.count('`') > 3:
            return True
        return False


# Singleton
whitelist_validator = WhitelistValidator()
