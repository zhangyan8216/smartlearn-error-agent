"""配置管理器测试"""
import os
import pytest
from config import AppConfig, PROVIDER_URLS


@pytest.fixture(autouse=True)
def reset_singleton():
    """每个测试重置单例"""
    AppConfig._instance = None
    yield
    AppConfig._instance = None


def test_singleton():
    a = AppConfig()
    b = AppConfig()
    assert a is b


def test_load_config():
    cfg = AppConfig().load()
    assert cfg._loaded is True


def test_get_nested():
    cfg = AppConfig().load()
    cfg._config = {"llm": {"model": "test-model", "nested": {"key": "val"}}}
    assert cfg.get("llm.model") == "test-model"
    assert cfg.get("llm.nested.key") == "val"
    assert cfg.get("llm.missing", "default") == "default"
    assert cfg.get("nonexistent.key") is None


def test_set_nested():
    cfg = AppConfig().load()
    cfg.set("llm.model", "new-model")
    assert cfg.get("llm.model") == "new-model"

    cfg.set("a.b.c", 42)
    assert cfg.get("a.b.c") == 42


def test_resolve_base_url_ollama():
    cfg = AppConfig().load()
    cfg._config = {"llm": {"provider": "ollama"}}
    cfg._resolve_base_url()
    assert cfg.llm_config["base_url"] == PROVIDER_URLS["ollama"]
    assert cfg.llm_config["api_key"] == "ollama"


def test_resolve_base_url_deepseek():
    cfg = AppConfig().load()
    cfg._config = {"llm": {"provider": "deepseek", "api_key": "sk-xxx"}}
    cfg._resolve_base_url()
    assert cfg.llm_config["base_url"] == PROVIDER_URLS["deepseek"]


def test_resolve_base_url_keeps_existing():
    cfg = AppConfig().load()
    cfg._config = {"llm": {"provider": "ollama", "base_url": "http://custom:9999/v1"}}
    cfg._resolve_base_url()
    assert cfg.llm_config["base_url"] == "http://custom:9999/v1"


def test_provider_urls_coverage():
    for provider in ["ollama", "mimo", "deepseek", "openai", "claude"]:
        assert provider in PROVIDER_URLS
        assert PROVIDER_URLS[provider].startswith("http")
