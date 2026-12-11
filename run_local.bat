@echo off
REM ==========================================
REM AI Infra Monitoring - Local Runner (No Docker)
REM ==========================================

set PROJECT_DIR=%~dp0
set PYTHON=python

echo ==========================================
echo AI Infra Monitoring - Local Runner
echo ==========================================
echo.

REM Check Python
%PYTHON% --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Install from python.org
    pause
    exit /b 1
)
echo [OK] Python found

REM Check MongoDB
echo.
echo Checking MongoDB...
mongosh --eval "db.runCommand('ping')" --quiet >nul 2>&1
if errorlevel 1 (
    echo [WARNING] MongoDB not detected locally.
    echo.
    echo You have 3 options:
    echo   1. Install MongoDB Community: https://www.mongodb.com/try/download/community
    echo   2. Use MongoDB Atlas (free cloud): https://www.mongodb.com/atlas
    echo   3. Continue anyway (API will fail without MongoDB)
    echo.
    set /p CHOICE="Continue anyway? (y/n): "
    if /i not "%CHOICE%"=="y" exit /b 1
) else (
    echo [OK] MongoDB is running
)

REM Setup virtual environment
echo.
echo Setting up Python environment...
cd /d "%PROJECT_DIR%"

if not exist venv (
    echo Creating virtual environment...
    %PYTHON% -m venv venv
)

call venv\Scripts\activate.bat

echo Installing API dependencies...
pip install -q -r requirements.txt
echo [OK] API dependencies installed

echo Installing Dashboard dependencies...
pip install -q -r requirements-dashboard.txt
echo [OK] Dashboard dependencies installed

REM Create .env if not exists
if not exist .env (
    copy .env.example .env
    echo [OK] Created .env from template
)

echo.
echo ==========================================
echo Starting Services (3 windows will open)
echo ==========================================

REM Window 1: FastAPI Backend
start "AI Infra - API" cmd /k "cd /d "%PROJECT_DIR%" && call venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --port 8000"

REM Window 2: Streamlit Dashboard
start "AI Infra - Dashboard" cmd /k "cd /d "%PROJECT_DIR%" && call venv\Scripts\activate.bat && python -m streamlit run dashboard.py --server.port 8501"

REM Window 3: Test helper
start "AI Infra - Test Commands" cmd /k "cd /d "%PROJECT_DIR%" && echo Run these commands to test: && echo. && echo for /L %i in (1,1,20) do ( && echo   set /a cpu=40+%%random%%%%20 && echo   curl -s -X POST http://localhost:8000/ingest -H "Content-Type: application/json" -d "{\"server_id\":\"web-01\",\"cpu_percent\":!cpu!,\"ram_percent\":50}" && echo   timeout /t 1 /nobreak >nul && echo ) && echo. && echo REM Spike to trigger anomaly: && echo curl -s -X POST http://localhost:8000/ingest -H "Content-Type: application/json" -d "{\"server_id\":\"web-01\",\"cpu_percent\":95,\"ram_percent\":50}" && echo. && echo curl http://localhost:8000/anomalies"

echo.
echo [OK] All services started!
echo.
echo Open these in your browser:
echo   API Docs:     http://localhost:8000/docs
echo   Dashboard:    http://localhost:8501
echo   Health Check: http://localhost:8000/health
echo.
echo Check the "AI Infra - Test Commands" window for test commands.
echo.
pause