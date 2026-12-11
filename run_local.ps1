<#
.SYNOPSIS
    Run AI Infrastructure Monitoring locally WITHOUT Docker
.DESCRIPTION
    Starts MongoDB (if installed), FastAPI backend, and Streamlit dashboard
    All in separate PowerShell windows so you can see logs
#>

# Configuration
$PROJECT_DIR = "C:\Users\mrpsa\Documents\Claude-Project\ai_infra_monitoring"
$PYTHON = "python"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "AI Infra Monitoring - Local Runner" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python
$pythonVersion = & $PYTHON --version 2>$null
if (-not $pythonVersion) {
    Write-Error "Python not found. Install from python.org"
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host "✓ Python: $pythonVersion" -ForegroundColor Green

# Check MongoDB
Write-Host ""
Write-Host "Checking MongoDB..." -ForegroundColor Yellow
$mongoRunning = $false
try {
    $result = & mongosh --eval "db.runCommand('ping')" --quiet 2>$null
    if ($result -match "ok") {
        Write-Host "✓ MongoDB is running" -ForegroundColor Green
        $mongoRunning = $true
    }
} catch {}

if (-not $mongoRunning) {
    Write-Warning "MongoDB not detected. You have 3 options:"
    Write-Host "  1. Install MongoDB Community: https://www.mongodb.com/try/download/community"
    Write-Host "  2. Run MongoDB in Docker (if you change mind): docker run -d -p 27017:27017 mongo:7"
    Write-Host "  3. Use MongoDB Atlas (free cloud): https://www.mongodb.com/atlas"
    Write-Host ""
    $choice = Read-Host "Continue anyway? (y/n) - API will fail without MongoDB"
    if ($choice -ne 'y') { exit 1 }
}

# Setup virtual environment
Write-Host ""
Write-Host "Setting up Python environment..." -ForegroundColor Yellow
Set-Location $PROJECT_DIR

if (-not (Test-Path "venv")) {
    Write-Host "Creating virtual environment..."
    & $PYTHON -m venv venv
}

# Activate venv
$venvPython = "$PROJECT_DIR\venv\Scripts\python.exe"
$venvPip = "$PROJECT_DIR\venv\Scripts\pip.exe"

Write-Host "Installing API dependencies..."
& $venvPip install -q -r requirements.txt
Write-Host "✓ API dependencies installed" -ForegroundColor Green

Write-Host "Installing Dashboard dependencies..."
& $venvPip install -q -r requirements-dashboard.txt
Write-Host "✓ Dashboard dependencies installed" -ForegroundColor Green

# Create .env if not exists
if (-not (Test-Path ".env")) {
    Copy-Item .env.example .env
    Write-Host "✓ Created .env from template" -ForegroundColor Green
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Starting Services (3 windows will open)" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# Window 1: MongoDB (if not running)
if (-not $mongoRunning) {
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PROJECT_DIR'; Write-Host 'MONGODB - Install MongoDB first or use Atlas'; Read-Host 'Press Enter to close'"
}

# Window 2: FastAPI Backend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PROJECT_DIR'; & '$venvPython' -m uvicorn app.main:app --reload --port 8000"

# Window 3: Streamlit Dashboard
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PROJECT_DIR'; & '$venvPython' -m streamlit run dashboard.py --server.port 8501"

Write-Host ""
Write-Host "✓ All services started!" -ForegroundColor Green
Write-Host ""
Write-Host "Open these in your browser:" -ForegroundColor Cyan
Write-Host "  API Docs:     http://localhost:8000/docs"
Write-Host "  Dashboard:    http://localhost:8501"
Write-Host "  Health Check: http://localhost:8000/health"
Write-Host ""
Write-Host "To test, run this in a NEW PowerShell window:" -ForegroundColor Yellow
Write-Host ""
Write-Host '  for ($i=1; $i -le 20; $i++) {'
Write-Host '    $cpu = Get-Random -Minimum 40 -Maximum 60'
Write-Host '    curl -s -X POST http://localhost:8000/ingest `'
Write-Host '      -H "Content-Type: application/json" `'
Write-Host '      -d "{\"server_id\":\"web-01\",\"cpu_percent\":$cpu,\"ram_percent\":50}"'
Write-Host '    Start-Sleep -Milliseconds 200'
Write-Host '  }'
Write-Host ''
Write-Host '  # Spike to trigger anomaly'
Write-Host '  curl -s -X POST http://localhost:8000/ingest `'
Write-Host '    -H "Content-Type: application/json" `'
Write-Host '    -d "{\"server_id\":\"web-01\",\"cpu_percent\":95,\"ram_percent\":50}"'
Write-Host ''
Write-Host "Press Enter to close this window..."
Read-Host