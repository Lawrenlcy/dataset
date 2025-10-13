@echo off
chcp 65001 > nul
echo ========================================
echo  重启后端服务
echo ========================================
echo.

echo [1/2] 停止现有进程...
taskkill /F /FI "IMAGENAME eq python.exe" /FI "WINDOWTITLE eq *uvicorn*" 2>nul
timeout /t 2 > nul

echo [2/2] 启动后端...
cd /d "%~dp0backend"
start "后端服务 - 社区团购" .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001

timeout /t 3 > nul
echo.
echo ========================================
echo  后端已启动！
echo ========================================
echo.
echo API文档: http://localhost:8001/docs
echo.
pause
