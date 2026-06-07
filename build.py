"""
PyInstaller 打包脚本
生成 Windows 安装包（单文件夹模式）
"""
import subprocess
import sys
import os
import shutil
from pathlib import Path

PROJECT = Path(__file__).parent
DIST = PROJECT / "dist"
BUILD = PROJECT / "build"
APP_NAME = "错题分析智能体"

# 清理旧构建
for d in [DIST / APP_NAME, BUILD]:
    if d.exists():
        print(f"清理 {d}...")
        shutil.rmtree(d)

# PyInstaller 参数
args = [
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--onedir",               # 单文件夹（启动更快）
    "--windowed",             # 无控制台窗口
    "--name", APP_NAME,
    # 附加数据文件
    "--add-data", f"web{os.pathsep}web",
    "--add-data", f"core{os.pathsep}core",
    "--add-data", f"prompts{os.pathsep}prompts",
    "--add-data", f"utils{os.pathsep}utils",
    "--add-data", f"config.yaml{os.pathsep}.",
    # 隐藏导入
    "--hidden-import", "uvicorn",
    "--hidden-import", "uvicorn.logging",
    "--hidden-import", "uvicorn.loops",
    "--hidden-import", "uvicorn.loops.auto",
    "--hidden-import", "uvicorn.protocols",
    "--hidden-import", "uvicorn.protocols.http",
    "--hidden-import", "uvicorn.protocols.http.auto",
    "--hidden-import", "uvicorn.protocols.websockets",
    "--hidden-import", "uvicorn.protocols.websockets.auto",
    "--hidden-import", "uvicorn.lifespan",
    "--hidden-import", "uvicorn.lifespan.on",
    "--hidden-import", "fastapi",
    "--hidden-import", "pydantic",
    "--hidden-import", "pydantic.deprecated",
    "--hidden-import", "starlette",
    "--hidden-import", "starlette.responses",
    "--hidden-import", "starlette.staticfiles",
    "--hidden-import", "httpx",
    "--hidden-import", "openai",
    "--hidden-import", "yaml",
    "--hidden-import", "dotenv",
    "--hidden-import", "PIL",
    "--hidden-import", "rapidocr_onnxruntime",
    "--hidden-import", "onnxruntime",
    # 排除不需要的大包
    "--exclude-module", "matplotlib",
    "--exclude-module", "pandas",
    "--exclude-module", "numpy",
    "--exclude-module", "tkinter",
    "--exclude-module", "PyQt5",
    "--exclude-module", "PyQt6",
    # 入口文件
    str(PROJECT / "main_desktop.py"),
]

print("=" * 60)
print(f"  打包 {APP_NAME}")
print("=" * 60)
print()

result = subprocess.run(args, cwd=str(PROJECT))

if result.returncode == 0:
    out_dir = DIST / APP_NAME
    exe_path = out_dir / f"{APP_NAME}.exe"
    size_mb = sum(f.stat().st_size for f in out_dir.rglob('*') if f.is_file()) / 1024 / 1024
    print()
    print("=" * 60)
    print(f"  ✅ 打包成功！")
    print(f"  📁 输出目录: {out_dir}")
    print(f"  🚀 可执行文件: {exe_path}")
    print(f"  💾 总大小: {size_mb:.1f} MB")
    print("=" * 60)
    print()
    print("运行方式:")
    print(f"  双击 {exe_path}")
    print(f"  或命令行: \"{exe_path}\"")
else:
    print()
    print("❌ 打包失败，请检查上方错误信息")
    sys.exit(1)
