@echo off
chcp 65001 >nul
title PPT Toolkit
cd /d e:\WEBcode\ppt-toolkit
echo ================================
echo   📊 PPT Toolkit
echo ================================
echo.
echo 正在启动...
start /B python server.py
timeout /t 2 /nobreak >nul
echo.
echo ================================
echo   ✅ 启动成功！复制下面的链接发给朋友：
echo ================================
echo.
ssh -o StrictHostKeyChecking=no -R 80:localhost:5000 serveo.net
echo.
pause
