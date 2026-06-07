"""
桌面版入口 — PyWebView 封装
启动 FastAPI 后端 + 原生窗口，可打包为 EXE
"""
import sys
import threading
import logging
from pathlib import Path

# 确保项目根在 sys.path
PROJECT_ROOT = Path(__file__).parent.resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 18760
APP_URL = f"http://{SERVER_HOST}:{SERVER_PORT}"


def start_server():
    """后台线程启动 FastAPI 服务"""
    import uvicorn
    from api_server import create_app
    app = create_app()
    config = uvicorn.Config(
        app,
        host=SERVER_HOST,
        port=SERVER_PORT,
        log_level="info",
        access_log=True,
    )
    server = uvicorn.Server(config)
    server.run()


def main():
    # 1) 启动后端服务
    logger.info(f"启动后端服务: {APP_URL}")
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # 2) 等待服务就绪
    import time
    import urllib.request
    for i in range(30):
        try:
            urllib.request.urlopen(APP_URL, timeout=1)
            logger.info("后端服务已就绪")
            break
        except Exception:
            time.sleep(0.5)
    else:
        logger.warning("后端服务启动超时，仍尝试打开窗口")

    # 3) 打开原生窗口
    import webview
    window = webview.create_window(
        title="错题分析与变式训练智能体",
        url=APP_URL,
        width=1100,
        height=780,
        min_size=(800, 600),
        resizable=True,
        text_select=True,
    )
    logger.info("打开桌面窗口")
    webview.start(debug=False)


if __name__ == "__main__":
    main()
