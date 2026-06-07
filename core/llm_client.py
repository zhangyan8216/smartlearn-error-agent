"""
统一 LLM 客户端 — 基于 OpenAI 兼容接口
支持: Ollama / DeepSeek / OpenAI / Claude / 自定义
"""
import os
import time
from typing import Generator
from openai import OpenAI
import httpx
from config import config


class LLMClient:
    def __init__(self, llm_config: dict = None):
        cfg = llm_config or config.llm_config
        self.provider = cfg.get("provider", "ollama")
        self.model = cfg.get("model", "qwen2.5:7b")
        self.base_url = cfg.get("base_url", "http://localhost:11434/v1")
        self.api_key = cfg.get("api_key", "ollama")
        self.temperature = cfg.get("temperature", 0.3)
        self.max_tokens = cfg.get("max_tokens", 16384)

        # 创建不使用代理的 httpx 客户端（trust_env=False 忽略系统代理设置）
        http_client = httpx.Client(trust_env=False, timeout=180.0)
        self.client = OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
            http_client=http_client,
        )

    def chat(self, messages: list[dict], temperature: float = None, max_tokens: int = None) -> str:
        """单轮对话，返回完整回复"""
        resp = self._call_with_retry(
            messages=messages,
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
            stream=False,
        )
        return resp.choices[0].message.content or ""

    def chat_stream(self, messages: list[dict], temperature: float = None, max_tokens: int = None) -> Generator[str, None, None]:
        """流式对话，逐块返回"""
        resp = self._call_with_retry(
            messages=messages,
            temperature=temperature or self.temperature,
            max_tokens=max_tokens or self.max_tokens,
            stream=True,
        )
        for chunk in resp:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta and delta.content:
                yield delta.content

    def _call_with_retry(self, messages, temperature, max_tokens, stream, retries=3):
        """带指数退避的重试"""
        for attempt in range(retries):
            try:
                return self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=stream,
                )
            except Exception as e:
                if attempt < retries - 1:
                    wait = 2 ** attempt
                    time.sleep(wait)
                else:
                    raise RuntimeError(f"LLM 调用失败（已重试{retries}次）: {e}") from e

    def list_local_models(self) -> list[str]:
        """列出本地 Ollama 模型"""
        if self.provider != "ollama":
            return [self.model]
        try:
            import urllib.request, json
            with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5) as r:
                data = json.loads(r.read())
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            return [self.model]

    def test_connection(self) -> tuple[bool, str]:
        """测试连接是否可用"""
        try:
            reply = self.chat([{"role": "user", "content": "你好，请回复'连接成功'"}], max_tokens=50)
            return True, f"连接成功: {reply[:50]}"
        except Exception as e:
            return False, f"连接失败: {e}"

    def reconfigure(self, llm_config: dict):
        """运行时重新配置"""
        self.__init__(llm_config)
