@echo off
chcp 65001 > nul
echo ================================
echo  社区团购拼单系统 - 快速启动
echo ================================
echo.

echo [1/2] 启动后端服务...
start "后端服务" cmd /k "cd /d %~dp0backend && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001"
timeout /t 3 > nul

echo [2/2] 启动前端服务...
start "前端服务" cmd /k "cd /d %~dp0frontend && npm run dev"
timeout /t 2 > nul

echo.
echo ================================
echo  启动完成！
echo ================================
echo.
echo 后端: http://localhost:8001/docs
echo 前端: http://localhost:3000
echo.
echo 用户中心: http://localhost:3000/user
echo 团长中心: http://localhost:3000/leader  
echo 管理后台: http://localhost:3000/admin
echo.
echo 按任意键打开浏览器...
pause > nul

start http://localhost:3000/user

echo.
echo 提示: 关闭此窗口不会停止服务
echo       需要在各自的命令窗口按 Ctrl+C 停止
echo.
pause
