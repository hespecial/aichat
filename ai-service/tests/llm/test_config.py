import os
import pytest
from pydantic import ValidationError

from app.llm.config import LLMConfig


def test_config_defaults(monkeypatch):
    """未设置环境变量时，api_key 缺失应报错"""
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with pytest.raises(ValidationError):
        LLMConfig()


def test_config_from_env(monkeypatch):
    """通过环境变量加载配置"""
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    config = LLMConfig()
    assert config.api_key == "test-key"
    assert config.base_url == "https://api.qnaigc.com/v1"
    assert config.model == "doubao-seed-2.0-pro"
    assert config.max_tokens == 2048
    assert config.temperature == 0.7
    assert config.max_history == 20


def test_config_override(monkeypatch):
    """环境变量可覆盖默认值"""
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "custom-model")
    monkeypatch.setenv("LLM_MAX_TOKENS", "4096")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.5")
    monkeypatch.setenv("LLM_MAX_HISTORY", "10")
    config = LLMConfig()
    assert config.model == "custom-model"
    assert config.max_tokens == 4096
    assert config.temperature == 0.5
    assert config.max_history == 10
