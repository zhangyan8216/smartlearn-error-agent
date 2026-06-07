@echo off
chcp 65001 >nul
echo ================================================
echo   错题分析智能体 — Windows EXE 打包脚本
echo ================================================
echo.

REM 检查 PyInstaller
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [安装] 正在安装 PyInstaller...
    pip install pyinstaller
)

echo [打包] 正在构建 EXE...
pyinstaller ^
    --noconfirm ^
    --onedir ^
    --windowed ^
    --name "错题分析智能体" ^
    --add-data "web;web" ^
    --add-data "core;core" ^
    --add-data "prompts;prompts" ^
    --add-data "utils;utils" ^
    --add-data "config.yaml;." ^
    --hidden-import "uvicorn" ^
    --hidden-import "uvicorn.logging" ^
    --hidden-import "uvicorn.loops" ^
    --hidden-import "uvicorn.loops.auto" ^
    --hidden-import "uvicorn.protocols" ^
    --hidden-import "uvicorn.protocols.http" ^
    --hidden-import "uvicorn.protocols.http.auto" ^
    --hidden-import "uvicorn.protocols.websockets" ^
    --hidden-import "uvicorn.protocols.websockets.auto" ^
    --hidden-import "uvicorn.lifespan" ^
    --hidden-import "uvicorn.lifespan.on" ^
    main_desktop.py

echo.
if errorlevel 1 (
    echo [错误] 打包失败，请检查上方错误信息
    pause
    exit /b 1
)

echo [完成] EXE 已生成在 dist\错题分析智能体\ 目录中
echo [运行] 双击 dist\错题分析智能体\错题分析智能体.exe 启动
echo.
pause
