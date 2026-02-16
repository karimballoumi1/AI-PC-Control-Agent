"""
Configuration module — loads environment variables and defines system constants.
All safety-critical paths and rules are centralized here.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ─── Paths ────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = Path(os.getenv("WORKSPACE_DIR", "C:/Users/Karim/AI_Agent_Workspace/"))
LOG_DIR = Path(os.getenv("LOG_DIR", str(BASE_DIR / "logs")))
IMAGE_OUTPUT_DIR = Path(os.getenv("IMAGE_OUTPUT_DIR", str(WORKSPACE_DIR / "generated_images")))

# ─── Ollama ───────────────────────────────────────────────────────────
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2:7b")
MODEL_TEMPERATURE = 0.2
MODEL_MAX_TOKENS = 1024

# ─── Server ──────────────────────────────────────────────────────────
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# ─── Safety Constants ────────────────────────────────────────────────
ALLOWED_DIRECTORIES = [
    str(WORKSPACE_DIR).replace("\\", "/"),
    str(Path.home()).replace("\\", "/"),
]

FORBIDDEN_PATHS = [
    "C:/Windows/System32",
    "C:/Windows/SysWOW64",
    "C:/Windows/system32",
    "C:/Program Files",
    "C:/Program Files (x86)",
    "C:/ProgramData",
    "C:/$Recycle.Bin",
]

FORBIDDEN_PATH_PATTERNS = [
    "system32",
    "syswow64",
    "\\registry",
    "\\appdata\\local\\microsoft",
    "\\windows\\",
    ".sys",
    "boot.ini",
    "ntoskrnl",
]

FORBIDDEN_COMMANDS = [
    "format",
    "diskpart",
    "reg ",
    "regedit",
    "net user",
    "net localgroup",
    "runas",
    "takeown",
    "icacls",
    "bcdedit",
    "shutdown",
    "taskkill /im",
    "del /f /s /q C:",
    "rmdir /s /q C:",
    "rm -rf /",
    "powershell -encodedcommand",
    "powershell -e ",
    "cmd /c",
    "wmic",
    "sc delete",
    "sc stop",
    "netsh",
    "cipher /w",
    "schtasks",
]

ALLOWED_APPLICATIONS = [
    "code",          # VS Code
    "notepad",
    "notepad++",
    "explorer",
    "calc",
    "mspaint",
    "chrome",
    "firefox",
    "msedge",
    "brave",
    "pycharm",
    "idea",          # IntelliJ IDEA
    "webstorm",
    "android studio",
    "cmd",
    "powershell",
    "terminal",
    "git",
    "npm",
    "npx",
    "node",
    "python",
    "pip",
    "venv",
    "flask",
    "django-admin",
    "create-react-app",
    "vite",
]

# ─── Execution ────────────────────────────────────────────────────────
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "1"))
EXECUTION_TIMEOUT = int(os.getenv("EXECUTION_TIMEOUT", "30"))

# ─── Logging ─────────────────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# ─── Voice ────────────────────────────────────────────────────────────
VOSK_MODEL_PATH = os.getenv("VOSK_MODEL_PATH", "./models/vosk-model-small-en-us-0.15")

# ─── Memory ──────────────────────────────────────────────────────────
MAX_CONVERSATION_TURNS = 20
MEMORY_COMPRESSION_THRESHOLD = 10

# ─── Ensure directories exist ────────────────────────────────────────
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
