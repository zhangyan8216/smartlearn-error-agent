"""
集中配置管理 — 单例模式
加载顺序: .env → config.yaml → UI 覆盖
"""
import os
import yaml
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录
BASE_DIR = Path(__file__).parent.resolve()

# provider → base_url 映射
PROVIDER_URLS = {
    "ollama": "http://localhost:11434/v1",
    "mimo": "https://token-plan-cn.xiaomimimo.com/v1",
    "deepseek": "https://api.deepseek.com",
    "openai": "https://api.openai.com/v1",
    "claude": "https://api.anthropic.com/v1",
}


class AppConfig:
    """单例配置管理器"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._loaded = False
        return cls._instance

    def load(self):
        """加载配置（可重复调用以刷新）"""
        # 1) .env
        env_path = BASE_DIR / ".env"
        if env_path.exists():
            load_dotenv(env_path)

        # 2) config.yaml
        yaml_path = BASE_DIR / "config.yaml"
        if yaml_path.exists():
            with open(yaml_path, "r", encoding="utf-8") as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = {}

        # 3) 环境变量覆盖 api_key
        llm = self._config.get("llm", {})
        if not llm.get("api_key"):
            env_key = os.getenv("LLM_API_KEY", "")
            if env_key:
                llm["api_key"] = env_key
            self._config["llm"] = llm

        # 4) 自动补全 base_url
        self._resolve_base_url()

        self._loaded = True
        return self

    def _resolve_base_url(self):
        """根据 provider 自动设置 base_url"""
        llm = self._config.get("llm", {})
        provider = llm.get("provider", "ollama")
        if not llm.get("base_url"):
            llm["base_url"] = PROVIDER_URLS.get(provider, "")
        # ollama 不需要真实 api_key
        if provider == "ollama" and not llm.get("api_key"):
            llm["api_key"] = "ollama"
        self._config["llm"] = llm

    # ---------- 读取 ----------

    def get(self, dotted_key: str, default=None):
        """用点号路径读取配置，如 'llm.model'"""
        keys = dotted_key.split(".")
        val = self._config
        for k in keys:
            if isinstance(val, dict):
                val = val.get(k)
            else:
                return default
            if val is None:
                return default
        return val

    # ---------- 修改 ----------

    def set(self, dotted_key: str, value):
        """用点号路径写入配置"""
        keys = dotted_key.split(".")
        d = self._config
        for k in keys[:-1]:
            d = d.setdefault(k, {})
        d[keys[-1]] = value

    def save(self):
        """将当前配置写回 config.yaml"""
        yaml_path = BASE_DIR / "config.yaml"
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(self._config, f, allow_unicode=True, default_flow_style=False)

    # ---------- 便捷属性 ----------

    @property
    def llm_config(self) -> dict:
        return self._config.get("llm", {})

    @property
    def ocr_config(self) -> dict:
        return self._config.get("ocr", {})

    @property
    def db_path(self) -> str:
        return str(BASE_DIR / self._config.get("database", {}).get("path", "data/errors.db"))

    @property
    def upload_dir(self) -> str:
        return str(BASE_DIR / self._config.get("app", {}).get("upload_dir", "data/uploads"))

    @property
    def variant_count(self) -> int:
        return self._config.get("app", {}).get("default_variant_count", 3)


# 全局单例
config = AppConfig().load()
