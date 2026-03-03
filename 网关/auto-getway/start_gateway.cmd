@echo off
chcp 65001 > nul
title LVGL 测试网关服务器 (增强版)
color 0A

echo ========================================
echo    LVGL 测试网关服务器 v3.0
echo    Web界面优化版
echo ========================================
echo.

echo [1/3] 检查环境...
python --version
if errorlevel 1 (
    echo [错误] 未找到 Python
    pause
    exit /b 1
)

echo.
echo [2/3] 启动服务器...
echo [信息] 服务器将在新窗口中启动
echo [信息] 请勿关闭新窗口以保持服务运行
echo.

start "LVGL Gateway" cmd /k "python api_server.py"

echo.
echo [3/3] 服务器信息...
echo ========================================
echo [成功] 服务器已启动!
echo.
echo 访问地址:
echo   主页面:    http://localhost:5000
echo   健康检查:  http://localhost:5000/api/health
echo   设备列表:  http://localhost:5000/api/devices
echo.
echo 特色功能:
echo   实时动态时钟
echo   系统状态监控
echo   设备管理界面
echo   API接口测试
echo.
echo 按任意键打开浏览器...
echo ========================================

pause > nul

start http://localhost:5000
start http://localhost:5000/api/health

echo.
echo 按任意键退出此窗口 (服务器会继续运行)...
pause > nul
exit