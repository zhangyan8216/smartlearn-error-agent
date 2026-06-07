"""
Android APK 入口 — Buildozer 要求 main.py 作为入口文件
实际逻辑在 main_mobile.py 中
"""
from main_mobile import main

if __name__ == '__main__':
    main()
