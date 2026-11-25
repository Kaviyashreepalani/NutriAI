@echo off
echo ====================================================
echo Starting NutriAI Backend and Frontend Services...
echo ====================================================

start "NutriAI Backend (Port 8001)" cmd /k "cd /d %~dp0backend && .venv\Scripts\activate && uvicorn app.main:app --reload --port 8001"
timeout /t 3 /nobreak >nul
start "NutriAI Frontend (Port 3000)" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo NutriAI services are starting!
echo Backend API:  http://127.0.0.1:8001/docs
echo Frontend App: http://localhost:3000/login
echo.
