@echo off
title Short Straddle Trading Bot - Launcher
color 0A

echo.
echo ════════════════════════════════════════════════════════════
echo          SHORT STRADDLE TRADING BOT - LAUNCHER
echo ════════════════════════════════════════════════════════════
echo.
echo This will start both:
echo   1. Flask API Server (Backend) - Port 5000
echo   2. React Dashboard (Frontend) - Port 3000
echo.
echo ════════════════════════════════════════════════════════════
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://www.python.org/
    pause
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js 16+ from https://nodejs.org/
    pause
    exit /b 1
)

echo [OK] Python found: 
python --version
echo [OK] Node.js found: 
node --version
echo.

REM Check if .env file exists
if not exist "config\.env" (
    echo [WARNING] config\.env file not found
    echo Please create config\.env with your Delta Exchange API credentials
    pause
)

echo ════════════════════════════════════════════════════════════
echo Starting servers...
echo ════════════════════════════════════════════════════════════
echo.

REM Start Flask server in a new window
echo [1/2] Starting Flask API Server (Backend)...
start "Flask API Server" cmd /k "python api_server.py"
timeout /t 3 /nobreak >nul

REM Start React dev server in a new window
echo [2/2] Starting React Dashboard (Frontend)...
cd dashboard-react
start "React Dashboard" cmd /k "npm start"
cd ..

echo.
echo ════════════════════════════════════════════════════════════
echo             SERVERS STARTED SUCCESSFULLY!
echo ════════════════════════════════════════════════════════════
echo.
echo Flask API:      http://localhost:5000
echo React Dashboard: http://localhost:3000
echo.
echo Two new windows have opened:
echo   - Flask API Server (Backend)
echo   - React Dashboard (Frontend)
echo.
echo Your browser should open automatically to:
echo   http://localhost:3000
echo.
echo To stop the servers:
echo   - Close both terminal windows
echo   - Or press Ctrl+C in each window
echo.
echo ════════════════════════════════════════════════════════════
echo.
pause