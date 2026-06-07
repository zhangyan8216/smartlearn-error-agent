@echo off
chcp 65001 >nul
echo ================================================
echo   错题分析智能体 — Android APK 构建
echo ================================================
echo.
echo 请先执行以下步骤：
echo.
echo   1. 打开 Docker Desktop
echo   2. 进入 Settings ^> Resources ^> Proxies
echo   3. 关闭 "Manual proxy configuration"
echo   4. 点击 "Apply ^& Restart"
echo   5. 等 Docker 重启后，按任意键继续
echo.
pause

echo [1/3] 构建 Docker 镜像...
docker build -t erroragent-builder build_apk
if errorlevel 1 (
    echo Docker 构建失败！请检查网络连接。
    pause
    exit /b 1
)

echo [2/3] 运行 Buildozer 构建 APK...
docker run --rm -v "%cd%\dist:/app/bin" erroragent-builder buildozer android debug
if errorlevel 1 (
    echo APK 构建失败！请检查上方错误信息。
    pause
    exit /b 1
)

echo [3/3] 完成！
echo.
echo APK 已生成在 dist\ 目录中
echo 将 APK 传到 Android 手机安装即可使用
echo.
pause
