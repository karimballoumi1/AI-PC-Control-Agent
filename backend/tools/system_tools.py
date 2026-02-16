"""
System Tools — Open applications, run terminal commands, control IDEs.
All operations go through safety validation before this point.
"""

import os
import subprocess
import shutil
from pathlib import Path
from typing import Optional

import structlog

from backend.config import EXECUTION_TIMEOUT

logger = structlog.get_logger(__name__)

# ─── IDE Detection ────────────────────────────────────────────────────

IDE_EXECUTABLES = {
    "vscode": ["code", "code.cmd"],
    "pycharm": ["pycharm64.exe", "pycharm.exe"],
    "idea": ["idea64.exe", "idea.exe"],
    "webstorm": ["webstorm64.exe", "webstorm.exe"],
    "android_studio": ["studio64.exe", "studio.exe"],
    "notepad++": ["notepad++.exe"],
}


def _find_ide(ide_name: str) -> Optional[str]:
    """Attempt to find an IDE executable on the system."""
    ide_key = ide_name.lower().replace(" ", "_").replace("-", "_")

    # Check known executables
    candidates = IDE_EXECUTABLES.get(ide_key, [ide_name])
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            return found

    return None


# ─── Tool Implementations ────────────────────────────────────────────

def open_application(name: str) -> dict:
    """
    Open an application by name.
    Uses 'start' command on Windows for registered applications.
    """
    logger.info("opening_application", name=name)

    try:
        # Use 'start' to open application on Windows
        process = subprocess.Popen(
            ["cmd", "/c", "start", "", name],
            shell=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # Don't wait for the application to close
        logger.info("application_opened", name=name, pid=process.pid)

        return {
            "status": "opened",
            "application": name,
            "pid": process.pid,
        }

    except FileNotFoundError:
        raise FileNotFoundError(f"Application not found: {name}")
    except Exception as e:
        raise RuntimeError(f"Failed to open application '{name}': {e}")


def run_terminal_command(command: str) -> dict:
    """
    Execute a terminal command and return its output.
    Command is executed with a timeout to prevent hanging.
    """
    logger.info("running_command", command=command)

    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=EXECUTION_TIMEOUT,
            cwd=str(Path.home()),
        )

        output = result.stdout.strip()
        error = result.stderr.strip()

        # Limit output size
        max_output = 5000
        if len(output) > max_output:
            output = output[:max_output] + "\n... (output truncated)"
        if len(error) > max_output:
            error = error[:max_output] + "\n... (error truncated)"

        logger.info(
            "command_completed",
            command=command,
            exit_code=result.returncode,
        )

        return {
            "status": "completed",
            "command": command,
            "exit_code": result.returncode,
            "stdout": output,
            "stderr": error,
        }

    except subprocess.TimeoutExpired:
        raise TimeoutError(f"Command timed out after {EXECUTION_TIMEOUT}s")
    except Exception as e:
        raise RuntimeError(f"Command execution failed: {e}")


def open_ide(project_path: str, ide: str = "vscode") -> dict:
    """
    Open a project in an IDE.
    Defaults to VS Code. Detects installed IDEs.
    """
    logger.info("opening_ide", ide=ide, project_path=project_path)

    # Validate project path exists
    proj_path = Path(project_path)
    if not proj_path.exists():
        raise FileNotFoundError(
            f"Project path '{project_path}' does not exist. Please create it and add files before opening the IDE."
        )

    # Find IDE executable
    ide_path = _find_ide(ide)
    if not ide_path:
        # Fallback to VS Code
        ide_path = shutil.which("code")
        if not ide_path:
            raise FileNotFoundError(
                f"IDE '{ide}' not found. VS Code fallback also not found."
            )
        ide = "vscode"

    try:
        process = subprocess.Popen(
            [ide_path, str(proj_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        logger.info("ide_opened", ide=ide, pid=process.pid)

        return {
            "status": "opened",
            "ide": ide,
            "project_path": str(proj_path),
            "pid": process.pid,
        }

    except Exception as e:
        raise RuntimeError(f"Failed to open IDE '{ide}': {e}")


def register_system_tools(registry):
    """Register all system tools with the tool registry."""
    registry.register(
        name="open_application",
        handler=open_application,
        description="Open a whitelisted application by name",
        parameters={"name": "string (application name)"},
    )
    registry.register(
        name="run_terminal_command",
        handler=run_terminal_command,
        description="Execute a terminal command and return output",
        parameters={"command": "string (shell command)"},
    )
    registry.register(
        name="open_ide",
        handler=open_ide,
        description="Open a project folder in an IDE (defaults to VS Code)",
        parameters={
            "project_path": "string (path to project)",
            "ide": "string (ide name, default: vscode)",
        },
    )
