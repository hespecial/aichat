from app.core.prompt_builder import build_messages


def test_basic_assembly():
    """基本消息组装：system + history + user"""
    history = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好啊"},
    ]
    result = build_messages("你是李白", history, "今天天气如何？")
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[-1] == {"role": "user", "content": "今天天气如何？"}
    assert len(result) == 4


def test_empty_history():
    """空历史：system + user"""
    result = build_messages("你是李白", [], "你好")
    assert len(result) == 2
    assert result[0] == {"role": "system", "content": "你是李白"}
    assert result[1] == {"role": "user", "content": "你好"}


def test_truncation():
    """超过 max_history 时截断旧消息"""
    history = [{"role": "user", "content": f"消息{i}"} for i in range(10)]
    result = build_messages("system", history, "最新消息", max_history=5)
    # system + max_history(5) + user_message = 7
    assert len(result) == 7
    assert result[-1] == {"role": "user", "content": "最新消息"}
    assert result[1]["content"] == "消息5"


def test_within_limit():
    """未超过 max_history 时不截断"""
    history = [
        {"role": "user", "content": "消息1"},
        {"role": "assistant", "content": "回复1"},
    ]
    result = build_messages("system", history, "消息2")
    assert len(result) == 4


def test_default_max_history():
    """默认 max_history=20"""
    history = [{"role": "user", "content": f"msg{i}"} for i in range(25)]
    result = build_messages("system", history, "new")
    # system + 20 history + user = 22
    assert len(result) == 22
