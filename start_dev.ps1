Write-Host "====================================================" -ForegroundColor Green
Write-Host "Starting NutriAI Backend and Frontend Services..." -ForegroundColor Green
Write-Host "====================================================" -ForegroundColor Green

$root = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; .venv\Scripts\activate; uvicorn app.main:app --reload --port 8001"
Start-Sleep -Seconds 2
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"

Write-Host "`nNutriAI is launching!" -ForegroundColor Cyan
Write-Host "Backend API:  http://127.0.0.1:8001/docs" -ForegroundColor Yellow
Write-Host "Frontend App: http://localhost:3000/login" -ForegroundColor Yellow
