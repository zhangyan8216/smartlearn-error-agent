"""
Android APK 入口 — Kivy + 内嵌 FastAPI + WebView
在 Android 设备上本地运行完整服务，WebView 加载前端
"""
import sys
import os
import threading
import logging
from pathlib import Path

# ====== Kivy 配置（必须在 import kivy 之前） ======
os.environ['KIVY_LOG_LEVEL'] = 'info'

# ====== 项目路径 ======
if getattr(sys, 'frozen', False):
    PROJECT_ROOT = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(__file__).parent
else:
    PROJECT_ROOT = Path(__file__).parent.resolve()

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Android 可写目录
def _get_data_dir():
    """获取数据目录（Android 用 app 目录，桌面用项目目录）"""
    try:
        # Android: 使用应用内部存储
        from jnius import autoclass
        context = autoclass('org.kivy.android.PythonActivity').mActivity
        files_dir = context.getFilesDir().getAbsolutePath()
        return Path(files_dir) / "data"
    except Exception:
        pass
    # 桌面调试
    d = PROJECT_ROOT / "data"
    d.mkdir(exist_ok=True)
    return d

DATA_DIR = _get_data_dir()
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# 设置环境变量供 api_server 使用
os.environ['DB_PATH'] = str(DATA_DIR / "errors.db")
os.environ['UPLOAD_DIR'] = str(UPLOAD_DIR)

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 18760
APP_URL = f"http://{SERVER_HOST}:{SERVER_PORT}"

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# ====== 服务启动 ======
_server_started = False

def start_server():
    """后台线程启动 FastAPI 服务"""
    global _server_started
    try:
        import uvicorn
        # 修改 config 以使用 Android 可写路径
        os.environ.setdefault('DB_PATH', str(DATA_DIR / "errors.db"))
        os.environ.setdefault('UPLOAD_DIR', str(UPLOAD_DIR))

        from api_server import create_app
        app = create_app()
        config = uvicorn.Config(
            app,
            host=SERVER_HOST,
            port=SERVER_PORT,
            log_level="info",
            access_log=False,
        )
        server = uvicorn.Server(config)
        _server_started = True
        server.run()
    except Exception as e:
        logger.error(f"服务启动失败: {e}")
        _server_started = True  # 标记为已尝试


# ====== Kivy 应用 ======
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.progressbar import ProgressBar
from kivy.clock import Clock
from kivy.core.window import Window

# 设置窗口背景色
Window.clearcolor = (0.95, 0.96, 0.97, 1)


class LoadingScreen(BoxLayout):
    """启动加载画面"""
    def __init__(self, **kwargs):
        super().__init__(
            orientation='vertical',
            padding=[40, 80, 40, 40],
            spacing=20,
            **kwargs
        )

        # 标题
        self.add_widget(Label(
            text='[b]错题分析智能体[/b]',
            markup=True,
            font_size='28sp',
            size_hint_y=0.25,
            color=(0.12, 0.16, 0.22, 1),
        ))

        # 副标题
        self.add_widget(Label(
            text='AI 错题分析 · 变式训练 · 错题锦集',
            font_size='14sp',
            size_hint_y=0.1,
            color=(0.42, 0.47, 0.53, 1),
        ))

        # 状态
        self.status_label = Label(
            text='正在启动服务...',
            font_size='16sp',
            size_hint_y=0.15,
            color=(0.42, 0.47, 0.53, 1),
        )
        self.add_widget(self.status_label)

        # 进度条
        self.progress = ProgressBar(max=100, value=0, size_hint_y=0.05)
        self.add_widget(self.progress)

        # 占位
        self.add_widget(Label(size_hint_y=0.45))


class ErrorAgentApp(App):
    """Kivy 主应用"""
    title = '错题分析智能体'

    def build(self):
        self.loading = LoadingScreen()
        return self.loading

    def on_start(self):
        """应用启动后"""
        # 启动后台服务
        threading.Thread(target=start_server, daemon=True).start()
        # 定时检查服务状态
        Clock.schedule_interval(self._check_server, 0.5)

    def _check_server(self, dt):
        """定时检查服务是否就绪"""
        import urllib.request
        import urllib.error

        try:
            req = urllib.request.urlopen(APP_URL, timeout=2)
            if req.status == 200:
                self.loading.status_label.text = '服务已就绪，正在加载...'
                self.loading.progress.value = 100
                Clock.schedule_once(self._load_webview, 0.3)
                return False  # 停止定时器
        except (urllib.error.URLError, OSError, Exception):
            pass

        # 更新进度
        self.loading.progress.value = min(self.loading.progress.value + 3, 95)
        self.loading.status_label.text = f'正在启动服务... ({int(self.loading.progress.value)}%)'
        return True  # 继续定时器

    def _load_webview(self, dt):
        """加载 WebView"""
        try:
            # 尝试使用 android WebView（通过 pyjnius）
            from jnius import autoclass
            WebView = autoclass('android.webkit.WebView')
            WebViewClient = autoclass('android.webkit.WebViewClient')
            WebSettings = autoclass('android.webkit.WebSettings')
            Activity = autoclass('org.kivy.android.PythonActivity')
            mActivity = Activity.mActivity

            # 创建 WebView
            webview = WebView(mActivity)
            settings = webview.getSettings()
            settings.setJavaScriptEnabled(True)
            settings.setDomStorageEnabled(True)
            settings.setAllowFileAccess(True)
            settings.setCacheMode(WebSettings.LOAD_DEFAULT)

            # 设置 WebViewClient（在应用内打开链接）
            webview.setWebViewClient(WebViewClient())

            # 加载页面
            webview.loadUrl(APP_URL)

            # 替换 Kivy 视图为 WebView
            mActivity.setContentView(webview)

            logger.info("Android WebView 已加载")
        except ImportError:
            # pyjnius 不可用（桌面调试模式）
            self.root.clear_widgets()
            self.root.add_widget(Label(
                text=f'服务已启动\n\n请在浏览器中访问:\n{APP_URL}',
                font_size='16sp',
                halign='center',
                valign='middle',
                color=(0.12, 0.16, 0.22, 1),
            ))
            logger.info("桌面模式：请在浏览器中访问 " + APP_URL)
        except Exception as e:
            logger.error(f"WebView 加载失败: {e}")
            self.root.clear_widgets()
            self.root.add_widget(Label(
                text=f'WebView 加载失败\n{e}\n\n请手动在浏览器中访问:\n{APP_URL}',
                font_size='14sp',
                halign='center',
                valign='middle',
                color=(0.75, 0.12, 0.12, 1),
            ))

    def on_pause(self):
        """应用进入后台"""
        return True

    def on_resume(self):
        """应用恢复前台"""
        pass


def main():
    ErrorAgentApp().run()


if __name__ == '__main__':
    main()
