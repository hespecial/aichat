import pytest

from app.llm.config import LLMConfig
from app.llm.client import LLMClient


@pytest.fixture
def config(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MAX_HISTORY", "5")
    return LLMConfig()


@pytest.fixture
def client(config):
    return LLMClient(config)


def test_build_messages_basic(client):
    """基本消息组装"""
    messages = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好啊"},
    ]
    result = client._build_messages("你是李白", messages, "今天天气如何？")
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[-1] == {"role": "user", "content": "今天天气如何？"}
    assert len(result) == 4


def test_build_messages_empty_history(client):
    """空历史"""
    result = client._build_messages("你是李白", [], "你好")
    assert len(result) == 2
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[1] == {"role": "user", "content": "你好"}


def test_build_messages_truncation(client):
    """超过 max_history 时截断旧消息"""
    messages = [
        {"role": "user", "content": f"消息{i}"}
        for i in range(10)
    ]
    result = client._build_messages("system", messages, "最新消息")
    # system + max_history(5) + user_message = 7
    assert len(result) == 7
    assert result[-1] == {"role": "user", "content": "最新消息"}
    # 截断后应保留消息5-9（最近5条）
    assert result[1]["content"] == "消息5"


def test_build_messages_within_limit(client):
    """未超过 max_history 时不截断"""
    messages = [
        {"role": "user", "content": "消息1"},
        {"role": "assistant", "content": "回复1"},
    ]
    result = client._build_messages("system", messages, "消息2")
    assert len(result) == 4
