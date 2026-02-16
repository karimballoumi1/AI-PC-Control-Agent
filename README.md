# 🤖 Autonomous AI PC Control Agent

> A secure, local-first autonomous AI assistant for Windows that can control files, applications, browsers, generate images, and more — all through structured, safety-validated tool execution.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat&logo=fastapi)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react)
![Ollama](https://img.shields.io/badge/Ollama-llama3:8b-black?style=flat)

---

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Deployment Instructions](#deployment-instructions)
- [Example Workflows](#example-workflows)
- [Security Best Practices](#security-best-practices)
- [API Reference](#api-reference)

---

## ✨ Features

| Feature | Description |
|---------|------------|
| 📁 **File Control** | Create, read, edit, list files in workspace |
| 💻 **App Control** | Open VS Code, browsers, terminals |
| 🌐 **Browser Automation** | Navigate, fill forms, click, post content |
| 🖼️ **Image Generation** | Generate images from text prompts (SDXL-Turbo) |
| 📸 **Screen Intelligence** | Capture screen, OCR text extraction |
| 🎙️ **Voice Control** | Speech-to-text (Vosk) + Text-to-speech (pyttsx3) |
| 🛡️ **3-Layer Safety** | Classification → Whitelist → Human approval |
| 🧠 **Memory** | Conversation history with automatic compression |
| 📝 **Audit Log** | Every action is logged with full traceability |

---

## 🏗️ Architecture

```
Frontend (React/Vite) ──→ FastAPI Gateway ──→ LangGraph Agent
                                                    │
                                              ┌─────┼─────┐
                                              │     │     │
                                           Planner Safety Executor
                                              │     │     │
                                              └─────┼─────┘
                                                    │
                                              Tool Registry
                                              │
                                    ┌─────┬───┴───┬─────┬──────┐
                                    Files System Browser Screen Voice
```

### Safety Pipeline

Every action goes through **3 layers**:

1. **Classification** — `SAFE` / `RISKY` / `CRITICAL` / `BLOCKED`
2. **Whitelist** — Path validation, command sanitization, app whitelist
3. **Human Confirmation** — RISKY/CRITICAL actions require explicit approval

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **Ollama** ([https://ollama.ai](https://ollama.ai))
- **Tesseract OCR** (for screen text extraction)

### 1. Install Ollama & Model

```powershell
# Install Ollama from https://ollama.ai
# Then pull the model:
ollama pull llama3:8b
ollama serve
```

### 2. Run Setup Script

```powershell
cd pc_cont
.\scripts\setup.ps1
```

### 3. Start Backend

```powershell
# Activate venv
.\.venv\Scripts\Activate.ps1

# Start server
python run.py
```

### 4. Start Frontend

```powershell
cd frontend
npm install
npm run dev
```

### 5. Open the App

Navigate to **http://localhost:5173**

---

## 📦 Deployment Instructions

### Step-by-Step Manual Setup

#### 1. Clone & Navigate
```powershell
cd C:\Users\Karim\OneDrive\Desktop\pc_cont
```

#### 2. Create Python Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

#### 3. Install Python Dependencies
```powershell
pip install -r requirements.txt
```

#### 4. Install Playwright Browser
```powershell
python -m playwright install chromium
```

#### 5. Install Tesseract OCR
Download from: https://github.com/UB-Mannheim/tesseract/wiki
Add to PATH after installation.

#### 6. Install Vosk Model (for voice)
```powershell
# Download small English model
mkdir models
cd models
# Download from https://alphacephei.com/vosk/models
# Extract vosk-model-small-en-us-0.15 into models/
```

#### 7. Configure Environment
```powershell
copy .env.example .env
# Edit .env as needed
```

#### 8. Create Workspace
```powershell
mkdir C:\Users\Karim\AI_Agent_Workspace
mkdir C:\Users\Karim\AI_Agent_Workspace\screenshots
mkdir C:\Users\Karim\AI_Agent_Workspace\generated_images
mkdir C:\Users\Karim\AI_Agent_Workspace\projects
```

#### 9. Start Ollama
```powershell
ollama serve
# In another terminal:
ollama pull llama3:8b
```

#### 10. Start Backend Server
```powershell
python run.py
# Server starts at http://localhost:8000
# API docs at http://localhost:8000/docs
```

#### 11. Start Frontend
```powershell
cd frontend
npm install
npm run dev
# Frontend at http://localhost:5173
```

---

## 🔄 Example Workflows

### Example: "Generate robot image and post to Facebook"

This is a multi-step workflow that demonstrates the full agent pipeline:

```
User: "Generate an image of a cute robot and post it to Facebook"

Step 1 — Agent Plans: generate_image
  Classification: SAFE
  → Executes immediately
  → Result: Image saved to C:/Users/Karim/AI_Agent_Workspace/generated_images/cute_robot_1234.png

Step 2 — Agent Plans: open_url("https://facebook.com")
  Classification: SAFE
  → Executes: Opens Facebook in Playwright browser

Step 3 — Agent Plans: post_content(text="Check out this cute robot! 🤖", media_path="...cute_robot.png")
  Classification: CRITICAL ⚠️
  → Requires User Approval
  → Modal appears: "Do you want to post to Facebook?"
  → User clicks "Approve"
  → Content is prepared (not auto-submitted for safety)
  → Agent shows preview screenshot

Step 4 — Agent Plans: click_element(submit_selector)
  Classification: RISKY ⚠️
  → Requires User Approval (final confirmation before actual post)
  → User clicks "Approve"
  → Post is submitted
```

### Example: "Create a Python project in VS Code"

```
User: "Create a new Python project called 'my_app' with a main.py file"

Step 1 — create_file: C:/Users/Karim/AI_Agent_Workspace/projects/my_app/main.py
  Classification: SAFE ✅
  → Creates file with starter code

Step 2 — open_ide: project_path=".../my_app"
  Classification: RISKY ⚠️
  → Asks approval → User approves
  → Opens VS Code with the project
```

---

## 🔒 Security Best Practices Checklist

### ✅ Implemented

- [x] **All actions classified** — SAFE/RISKY/CRITICAL/BLOCKED
- [x] **Path whitelist** — Only `C:/Users/Karim/AI_Agent_Workspace/` allowed
- [x] **Command blacklist** — `format`, `reg`, `net user`, `runas`, etc. blocked
- [x] **Path traversal prevention** — `..` in paths is rejected
- [x] **Obfuscation detection** — Base64, hex, URL-encoded commands blocked
- [x] **Human approval** — RISKY/CRITICAL actions require explicit confirmation
- [x] **Execution timeout** — All tools timeout after 30 seconds
- [x] **File size limits** — Max 1MB for file reads
- [x] **Output truncation** — Command output limited to 5000 chars
- [x] **Structured JSON only** — No free-form execution
- [x] **Full audit log** — Every action logged with timestamp and result
- [x] **Application whitelist** — Only known-safe apps can be opened
- [x] **Dangerous parameter detection** — `password`, `credential`, `exploit`, etc.
- [x] **No self-modification** — Agent cannot modify its own code
- [x] **Single browser context** — Reuses one context to prevent resource abuse
- [x] **Memory compression** — Prevents context window overflow

### 🚫 Explicitly Prevented

- [x] No access to System32, registry, or system files
- [x] No privilege escalation (`runas`, `net localgroup`)
- [x] No password/credential extraction
- [x] No network exploitation tools
- [x] No silent background execution
- [x] No deletion of system files
- [x] No encoded/obfuscated command execution
- [x] No unrestricted command chaining

### 📋 Additional Recommendations

1. **Run as limited user** — Never run the agent as Administrator
2. **Firewall rules** — Restrict outbound connections to known domains
3. **Antivirus** — Keep Windows Defender active
4. **Regular log review** — Check `logs/agent.log` periodically
5. **Backup workspace** — Back up AI_Agent_Workspace regularly
6. **Update dependencies** — Keep all packages updated
7. **Network isolation** — Consider running in a sandboxed environment
8. **Rate limiting** — Add API rate limiting in production

---

## 📡 API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Send a message to the agent |
| `/api/approve` | POST | Approve/reject a pending action |
| `/api/voice` | POST | Voice interaction (STT → Chat → TTS) |
| `/api/status` | GET | System status |
| `/api/tools` | GET | List available tools |
| `/api/history/{id}` | GET | Get session history |
| `/api/actions` | GET | Get action audit log |
| `/api/pending` | GET | Get pending approvals |
| `/ws/{session_id}` | WS | Real-time WebSocket chat |

### Chat Request
```json
POST /api/chat
{
  "message": "Create a file called hello.txt with content 'Hello World'",
  "session_id": "optional-uuid"
}
```

### Chat Response
```json
{
  "session_id": "uuid",
  "response": "✅ create_file executed successfully...",
  "requires_approval": false,
  "pending_action_id": null
}
```

### Approval Request
```json
POST /api/approve
{
  "action_id": "uuid",
  "approved": true,
  "session_id": "uuid"
}
```

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM | Ollama + llama3:8b (Q4_K_M) |
| Agent | LangGraph (state graph) |
| Backend | FastAPI + Uvicorn |
| Frontend | React 18 + Vite |
| Browser | Playwright (Chromium) |
| Screen | mss + Pillow + pytesseract |
| Image Gen | SDXL-Turbo (diffusers) |
| Voice STT | Vosk (offline) |
| Voice TTS | pyttsx3 |
| Logging | structlog (JSON) |

---

## 📜 License

Built for personal use. Use responsibly.

---

*Built with ❤️ for secure local AI automation.*
