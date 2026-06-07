#!/bin/bash
# 一键构建 APK 脚本（WSL root 模式）
set -u

echo "[1/5] 修复网络..."
ip route del default via 198.18.0.2 dev eth0 2>/dev/null || true
ip route add default via 192.168.1.1 dev eth3 2>/dev/null || true
echo "nameserver 8.8.8.8" > /etc/resolv.conf
echo "nameserver 223.5.5.5" >> /etc/resolv.conf
git config --global http.sslVerify false
git config --global https.sslVerify false
curl -s --connect-timeout 5 https://www.baidu.com >/dev/null 2>&1 && echo "Network OK" || echo "Network FAILED"

echo "[2/5] 安装系统依赖..."
apt-get update -qq 2>/dev/null || true
apt-get install -y -qq git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev cmake libffi-dev libssl-dev 2>/dev/null || true
echo "SYSTEM_DEPS_DONE"

echo "[3/5] 配置 Python..."
rm -f /usr/lib/python3.12/EXTERNALLY-MANAGED 2>/dev/null || true
pip3 install --break-system-packages -i https://pypi.tuna.tsinghua.edu.cn/simple buildozer cython 2>&1 | tail -3
export PATH="/root/.local/bin:$PATH"

echo "[4/5] 准备构建目录..."
BUILD_DIR="/tmp/erroragent_build"
rm -rf "$BUILD_DIR"
mkdir -p "$BUILD_DIR/data/uploads"
WIN_DIR="/mnt/d/学习智能体"
cp "$WIN_DIR/main_mobile.py" "$BUILD_DIR/"
cp "$WIN_DIR/buildozer.spec" "$BUILD_DIR/"
cp "$WIN_DIR/config.yaml" "$BUILD_DIR/"
cp "$WIN_DIR/api_server.py" "$BUILD_DIR/"
cp "$WIN_DIR/config.py" "$BUILD_DIR/"
cp -r "$WIN_DIR/core" "$BUILD_DIR/"
cp -r "$WIN_DIR/prompts" "$BUILD_DIR/"
cp -r "$WIN_DIR/utils" "$BUILD_DIR/"
cp -r "$WIN_DIR/web" "$BUILD_DIR/"

# SDK 许可证
SDK_DIR="/root/.buildozer/android/platform/android-sdk"
mkdir -p "$SDK_DIR/licenses"
printf "\n24333f8a63b6825ea9c5514f83c2829b004d1fee\n" > "$SDK_DIR/licenses/android-sdk-license"
printf "\n84831b9409646a918e30573bab4c9c91346d8abd\n" > "$SDK_DIR/licenses/android-sdk-preview-license"
printf "\nd56f5187479451eabf01fb78af6dfcb131a6481e\n" >> "$SDK_DIR/licenses/android-sdk-license"

cd "$BUILD_DIR"

echo "[5/5] 开始构建 APK..."
export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$JAVA_HOME/bin:$HOME/.local/bin:$PATH"
echo "y" | buildozer android debug 2>&1
BUILD_RESULT=$?

echo ""
if [ $BUILD_RESULT -eq 0 ]; then
    echo "APK BUILD SUCCESS!"
    mkdir -p "/mnt/d/学习智能体/dist"
    cp "$BUILD_DIR/bin/"*.apk "/mnt/d/学习智能体/dist/" 2>/dev/null && echo "APK copied to D:\\学习智能体\\dist\\" || echo "Check $BUILD_DIR/bin/"
else
    echo "APK BUILD FAILED (exit code $BUILD_RESULT)"
fi
