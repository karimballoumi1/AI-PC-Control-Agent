# Setup Script for AI PC Control Agent
# Run this in PowerShell as Administrator

Write-Host "╔════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   AI PC Control Agent — Setup Script               ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════╝" -ForegroundColor Cyan

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

# 1. Check Python
Write-Host "`n[1/7] Checking Python..." -ForegroundColor Yellow
try {
    $pyVersion = python --version 2>&1
    Write-Host "  ✅ $pyVersion" -ForegroundColor Green
} catch {
    Write-Host "  ❌ Python not found. Install Python 3.10+ from python.org" -ForegroundColor Red
    exit 1
}

# 2. Create virtual environment
Write-Host "`n[2/7] Creating virtual environment..." -ForegroundColor Yellow
if (-not (Test-Path "$ProjectRoot\.venv")) {
    python -m venv "$ProjectRoot\.venv"
    Write-Host "  ✅ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "  ✅ Virtual environment already exists" -ForegroundColor Green
}

# Activate venv
& "$ProjectRoot\.venv\Scripts\Activate.ps1"

# 3. Install Python dependencies
Write-Host "`n[3/7] Installing Python dependencies..." -ForegroundColor Yellow
pip install -r "$ProjectRoot\requirements.txt" --quiet
Write-Host "  ✅ Dependencies installed" -ForegroundColor Green

# 4. Install Playwright browsers
Write-Host "`n[4/7] Installing Playwright browser..." -ForegroundColor Yellow
python -m playwright install chromium
Write-Host "  ✅ Playwright Chromium installed" -ForegroundColor Green

# 5. Check Ollama
Write-Host "`n[5/7] Checking Ollama..." -ForegroundColor Yellow
try {
    $ollamaVersion = ollama --version 2>&1
    Write-Host "  ✅ Ollama: $ollamaVersion" -ForegroundColor Green
    
    Write-Host "  Pulling llama3:8b model (this may take a while)..." -ForegroundColor Yellow
    ollama pull llama3:8b
    Write-Host "  ✅ llama3:8b model ready" -ForegroundColor Green
} catch {
    Write-Host "  ⚠️ Ollama not found. Install from https://ollama.ai" -ForegroundColor Red
    Write-Host "  After installing, run: ollama pull llama3:8b" -ForegroundColor Yellow
}

# 6. Setup frontend
Write-Host "`n[6/7] Setting up frontend..." -ForegroundColor Yellow
Set-Location "$ProjectRoot\frontend"
if (-not (Test-Path "node_modules")) {
    npm install --silent
    Write-Host "  ✅ Frontend dependencies installed" -ForegroundColor Green
} else {
    Write-Host "  ✅ Frontend dependencies already installed" -ForegroundColor Green
}

# 7. Create workspace directory
Write-Host "`n[7/7] Creating workspace directory..." -ForegroundColor Yellow
$workspace = "C:\Users\Karim\AI_Agent_Workspace"
New-Item -ItemType Directory -Path $workspace -Force | Out-Null
New-Item -ItemType Directory -Path "$workspace\screenshots" -Force | Out-Null
New-Item -ItemType Directory -Path "$workspace\generated_images" -Force | Out-Null
New-Item -ItemType Directory -Path "$workspace\projects" -Force | Out-Null
Write-Host "  ✅ Workspace created at $workspace" -ForegroundColor Green

# 8. Create .env from example
Set-Location $ProjectRoot
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "`n  ✅ .env file created from template" -ForegroundColor Green
}

Write-Host "`n╔════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║   ✅ Setup Complete!                                ║" -ForegroundColor Green
Write-Host "║                                                     ║" -ForegroundColor Green
Write-Host "║   Start the backend:                                ║" -ForegroundColor Green
Write-Host "║     python run.py                                   ║" -ForegroundColor Green
Write-Host "║                                                     ║" -ForegroundColor Green
Write-Host "║   Start the frontend:                               ║" -ForegroundColor Green
Write-Host "║     cd frontend && npm run dev                      ║" -ForegroundColor Green
Write-Host "║                                                     ║" -ForegroundColor Green
Write-Host "║   Make sure Ollama is running:                      ║" -ForegroundColor Green
Write-Host "║     ollama serve                                    ║" -ForegroundColor Green
Write-Host "╚════════════════════════════════════════════════════╝" -ForegroundColor Green
