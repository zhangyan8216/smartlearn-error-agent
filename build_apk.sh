#!/bin/bash
# =====================================================
# APK 构建脚本 — 在 WSL Ubuntu 中运行
# 用法: wsl bash build_apk.sh
# =====================================================
set -e

echo "=============================================="
echo "  错题分析智能体 — Android APK 构建"
echo "=============================================="
echo ""

# 项目路径（WSL 挂载的 Windows 路径）
WIN_DIR="/mnt/d/学习智能体"
BUILD_DIR="$HOME/erroragent_build"

# 1) 安装依赖
echo "[1/5] 安装系统依赖..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    git zip unzip openjdk-17-jdk python3-pip \
    autoconf libtool pkg-config zlib1g-dev \
    libncurses5-dev libncursesw5-dev libtinfo5 \
    cmake libffi-dev libssl-dev 2>/dev/null

# 设置 JAVA_HOME
export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$JAVA_HOME/bin:$PATH"

# 2) 安装 Buildozer
echo "[2/5] 安装 Buildozer..."
pip3 install --user --upgrade buildozer cython 2>/dev/null
export PATH="$HOME/.local/bin:$PATH"

# 3) 准备构建目录
echo "[3/5] 准备构建目录..."
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR"

# 复制必要文件
cp "$WIN_DIR/main_mobile.py" "$BUILD_DIR/"
cp "$WIN_DIR/buildozer.spec" "$BUILD_DIR/"
cp "$WIN_DIR/config.yaml" "$BUILD_DIR/"
cp -r "$WIN_DIR/core" "$BUILD_DIR/"
cp -r "$WIN_DIR/prompts" "$BUILD_DIR/"
cp -r "$WIN_DIR/utils" "$BUILD_DIR/"
cp -r "$WIN_DIR/api_server.py" "$BUILD_DIR/"
cp -r "$WIN_DIR/config.py" "$BUILD_DIR/"
cp -r "$WIN_DIR/web" "$BUILD_DIR/"

# 创建 data 目录
mkdir -p "$BUILD_DIR/data/uploads"

cd "$BUILD_DIR"

# 4) 构建 APK
echo "[4/5] 开始构建 APK（首次约 30-60 分钟）..."
echo "      需要下载 Android SDK、NDK 和编译 Python..."
echo ""
buildozer android debug

# 5) 复制 APK 到 Windows
echo "[5/5] 复制 APK 到项目目录..."
if [ -f "$BUILD_DIR/bin/"*.apk ]; then
    cp "$BUILD_DIR/bin/"*.apk "$WIN_DIR/dist/"
    APK_NAME=$(ls "$BUILD_DIR/bin/"*.apk | head -1 | xargs basename)
    echo ""
    echo "=============================================="
    echo "  APK 构建成功！"
    echo "  文件: D:\\学习智能体\\dist\\$APK_NAME"
    echo "=============================================="
    echo ""
    echo "安装方式："
    echo "  1. 将 APK 传到 Android 手机"
    echo "  2. 在手机上打开 APK 安装"
    echo "  3. 首次运行需要联网（LLM API 调用）"
else
    echo "APK 构建失败，请检查上方错误信息"
    exit 1
fi
