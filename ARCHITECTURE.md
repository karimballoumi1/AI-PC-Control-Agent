# 🤖 Autonomous AI PC Control Agent — Architecture Document

## System Overview

A **secure, local-first** autonomous AI assistant that runs entirely on Windows using Ollama + Llama 3 8B (Q4). It can control files, applications, browsers, generate images, capture screens, and respond via voice — all through a structured, safety-validated tool execution pipeline.

---

## 1. System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          FRONTEND (React + Vite)                        │
│  ┌──────────┐  ┌──────────────┐  ┌────────────┐  ┌──────────────────┐  │
│  │ Chat UI  │  │ Voice Panel  │  │ Action Log │  │ Safety Dashboard │  │
│  └────┬─────┘  └──────┬───────┘  └─────┬──────┘  └────────┬─────────┘  │
│       │               │               │                   │             │
│       └───────────────┴───────────────┴───────────────────┘             │
│                              │  WebSocket + REST                        │
└──────────────────────────────┼──────────────────────────────────────────┘
                               │
┌──────────────────────────────┼──────────────────────────────────────────┐
│                      BACKEND (FastAPI + LangGraph)                      │
│                              │                                          │
│  ┌───────────────────────────▼────────────────────────────────────┐     │
│  │                     API GATEWAY (FastAPI)                      │     │
│  │  /chat  /voice  /action  /history  /status  /approve          │     │
│  └───────────────────────────┬────────────────────────────────────┘     │
│                              │                                          │
│  ┌───────────────────────────▼────────────────────────────────────┐     │
│  │                   LANGGRAPH AGENT WORKFLOW                     │     │
│  │                                                                │     │
│  │  ┌──────────┐    ┌────────────┐    ┌──────────────────────┐   │     │
│  │  │ PLANNER  │───▶│  SAFETY    │───▶│  TOOL EXECUTOR       │   │     │
│  │  │  NODE    │    │ VALIDATOR  │    │  NODE                │   │     │
│  │  └──────────┘    │  NODE      │    └──────────┬───────────┘   │     │
│  │       ▲          └────────────┘               │               │     │
│  │       │                                       │               │     │
│  │  ┌────┴──────────────────────────────────┐    │               │     │
│  │  │          MEMORY STATE NODE            │◀───┘               │     │
│  │  │  (conversation + action history)      │                    │     │
│  │  └───────────────────────────────────────┘                    │     │
│  └────────────────────────────────────────────────────────────────┘     │
│                              │                                          │
│  ┌───────────────────────────▼────────────────────────────────────┐     │
│  │                      SAFETY MIDDLEWARE                         │     │
│  │  ┌────────────────┐  ┌──────────────┐  ┌───────────────────┐  │     │
│  │  │ Layer 1:       │  │ Layer 2:     │  │ Layer 3:          │  │     │
│  │  │ Classification │─▶│ Whitelist    │─▶│ Human Confirm     │  │     │
│  │  │ SAFE/RISKY/    │  │ Path check   │  │ (if RISKY/CRIT)   │  │     │
│  │  │ CRITICAL       │  │ Cmd check    │  │                   │  │     │
│  │  └────────────────┘  └──────────────┘  └───────────────────┘  │     │
│  └────────────────────────────────────────────────────────────────┘     │
│                              │                                          │
│  ┌───────────────────────────▼────────────────────────────────────┐     │
│  │                       TOOL LAYER                               │     │
│  │  ┌────────┐ ┌────────┐ ┌─────────┐ ┌────────┐ ┌────────────┐ │     │
│  │  │ File   │ │ System │ │ Browser │ │ Screen │ │ Image Gen  │ │     │
│  │  │ Tools  │ │ Tools  │ │ Tools   │ │ Tools  │ │ Tools      │ │     │
│  │  └────────┘ └────────┘ └─────────┘ └────────┘ └────────────┘ │     │
│  │  ┌────────────────────┐                                       │     │
│  │  │ Voice Tools        │                                       │     │
│  │  └────────────────────┘                                       │     │
│  └────────────────────────────────────────────────────────────────┘     │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                    MODEL LAYER (Ollama)                          │   │
│  │  ┌──────────────────┐  ┌──────────────────────────────────────┐ │   │
│  │  │ llama3:8b-q4     │  │ System Prompt + Tool Definitions     │ │   │
│  │  │ temp=0.2         │  │ Structured JSON output               │ │   │
│  │  └──────────────────┘  └──────────────────────────────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘

External Dependencies:
  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────────┐
  │ Playwright  │  │ Tesseract  │  │ Stable Diff│  │ pyttsx3/Vosk   │
  │ (Browser)   │  │ (OCR)      │  │ Tiny (Img) │  │ (Voice)        │
  └────────────┘  └────────────┘  └────────────┘  └────────────────┘
```

---

## 2. Folder Structure

```
pc_cont/
├── ARCHITECTURE.md
├── README.md
├── requirements.txt
├── .env.example
├── run.py                          # Entry point
│
├── backend/
│   ├── __init__.py
│   ├── main.py                     # FastAPI application
│   ├── config.py                   # Configuration & constants
│   │
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── graph.py                # LangGraph workflow definition
│   │   ├── nodes/
│   │   │   ├── __init__.py
│   │   │   ├── planner.py          # Planning/reasoning node
│   │   │   ├── safety.py           # Safety validation node
│   │   │   ├── executor.py         # Tool execution node
│   │   │   └── memory.py           # Memory state management
│   │   └── prompts.py              # System prompts & templates
│   │
│   ├── safety/
│   │   ├── __init__.py
│   │   ├── classifier.py           # Action classification (SAFE/RISKY/CRITICAL)
│   │   ├── whitelist.py            # Path & command whitelisting
│   │   ├── validator.py            # Combined safety validator
│   │   └── rules.py                # Safety rules definitions
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── registry.py             # Tool registry & dispatcher
│   │   ├── file_tools.py           # File system operations
│   │   ├── system_tools.py         # Application & terminal control
│   │   ├── browser_tools.py        # Playwright browser automation
│   │   ├── screen_tools.py         # Screen capture & OCR
│   │   ├── image_tools.py          # Image generation
│   │   └── voice_tools.py          # Speech-to-text / text-to-speech
│   │
│   ├── memory/
│   │   ├── __init__.py
│   │   ├── store.py                # In-memory conversation store
│   │   └── compressor.py           # Memory summary compression
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── schemas.py              # Pydantic models
│   │   └── ollama_client.py        # Ollama API wrapper
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py               # Structured logging
│       └── helpers.py              # Utility functions
│
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   ├── public/
│   │   └── favicon.ico
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── App.css
│       ├── index.css
│       ├── components/
│       │   ├── ChatPanel.jsx
│       │   ├── VoicePanel.jsx
│       │   ├── ActionLog.jsx
│       │   ├── SafetyDashboard.jsx
│       │   ├── ApprovalModal.jsx
│       │   └── StatusBar.jsx
│       ├── hooks/
│       │   ├── useWebSocket.js
│       │   ├── useVoice.js
│       │   └── useApi.js
│       └── utils/
│           └── api.js
│
├── scripts/
│   ├── setup.ps1                   # Windows setup script
│   ├── install_ollama.ps1          # Ollama installation
│   └── test_tools.py               # Tool testing script
│
├── logs/
│   └── .gitkeep
│
├── workspace/                      # AI Agent Workspace (safe zone)
│   └── .gitkeep
│
└── tests/
    ├── __init__.py
    ├── test_safety.py
    ├── test_tools.py
    └── test_agent.py
```

---

## 3. Data Flow

```
User Input (text/voice)
       │
       ▼
   API Gateway
       │
       ▼
   Planner Node ──────────── Ollama (llama3:8b-q4)
       │                         │
       │  structured JSON        │  tool call suggestion
       ▼                         │
   Safety Validator ◀────────────┘
       │
       ├── SAFE ──────────▶ Execute immediately
       ├── RISKY ─────────▶ Request user approval → Execute on confirm
       └── CRITICAL ──────▶ Request user approval + log → Execute on confirm
                                    │
                                    ▼
                              Tool Executor
                                    │
                                    ▼
                              Memory Update
                                    │
                                    ▼
                              Response to User
```

---

## 4. Security Model

### Threat Model
| Threat | Mitigation |
|--------|-----------|
| Path traversal | Whitelist enforcement + path normalization |
| Command injection | Command whitelist + argument sanitization |
| Self-modification | Agent code directory is read-only in config |
| Privilege escalation | No admin commands allowed |
| Data exfiltration | Network tool restricted to browser only |
| Infinite loops | Max retry = 1, execution timeout = 30s |
| Prompt injection | Structured JSON-only output, no free-form exec |

### Safety Classification Rules
| Action | Classification |
|--------|---------------|
| Read file in workspace | SAFE |
| Create file in workspace | SAFE |
| List directory in workspace | SAFE |
| Open application | RISKY |
| Run terminal command | RISKY |
| Delete file | CRITICAL |
| Browser form fill | RISKY |
| Post to social media | CRITICAL |
| Modify system files | BLOCKED |
| Access registry | BLOCKED |

---

## 5. Hardware Optimization Strategy

| Component | Optimization |
|-----------|-------------|
| LLM | Q4 quantization, 4-bit, ~4.5GB VRAM |
| Prompts | Short, templated, <500 tokens |
| Temperature | 0.2 (deterministic) |
| Memory | Summary compression after 10 turns |
| Image Gen | Tiny Stable Diffusion or SDXL-Turbo (CPU) |
| Browser | Single Playwright context, reuse |
| OCR | Tesseract (CPU, lightweight) |
| Voice | Vosk (offline STT) + pyttsx3 (TTS) |
| Caching | LRU cache for repeated queries |

---

## 6. Technology Stack

| Layer | Technology |
|-------|-----------|
| LLM | Ollama + llama3:8b (Q4_K_M) |
| Agent Framework | LangGraph |
| Backend | FastAPI + Uvicorn |
| Frontend | React + Vite |
| Browser Automation | Playwright |
| Screen Capture | mss + Pillow |
| OCR | pytesseract + Tesseract |
| Image Gen | diffusers (SDXL-Turbo tiny) |
| Voice STT | vosk |
| Voice TTS | pyttsx3 |
| Logging | Python logging + structlog |
| Database | SQLite (action logs) |
