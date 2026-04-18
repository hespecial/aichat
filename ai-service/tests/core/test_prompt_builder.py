from unittest.mock import patch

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
    assert len(result) == 22


def test_no_skills_leaves_prompt_unchanged():
    """skills=None 时不追加技能提示"""
    result = build_messages("你是李白", [], "你好", skills=None)
    assert result[0]["content"] == "你是李白"


def test_empty_skills_leaves_prompt_unchanged():
    """skills=[] 时不追加技能提示"""
    result = build_messages("你是李白", [], "你好", skills=[])
    assert result[0]["content"] == "你是李白"


@patch("app.core.prompt_builder.get_tools_definitions")
def test_skills_appended_to_system_prompt(mock_get_defs):
    """skills 非空时追加技能提示到 system_prompt，使用角色技能显示名"""
    mock_get_defs.return_value = [
        {"type": "function", "function": {"name": "weather", "description": "查询天气"}},
        {"type": "function", "function": {"name": "news", "description": "查询新闻"}},
    ]
    skills = [
        {"name": "观星", "id": "weather", "desc": "预测天气"},
        {"name": "八卦", "id": "news", "desc": "获取热点新闻"},
    ]
    result = build_messages("你是诸葛亮", [], "今天天气如何？", skills=skills)
    prompt = result[0]["content"]
    assert prompt.startswith("你是诸葛亮")
    assert "观星" in prompt
    assert "八卦" in prompt
    assert "预测天气" in prompt
    assert "角色语气" in prompt
    mock_get_defs.assert_called_once_with(["weather", "news"])


@patch("app.core.prompt_builder.get_tools_definitions")
def test_unimplemented_skills_are_filtered_out(mock_get_defs):
    """没有工具实现的技能不出现在提示中"""
    mock_get_defs.return_value = [
        {"type": "function", "function": {"name": "weather", "description": "查询天气"}},
    ]
    skills = [
        {"name": "观星", "id": "weather", "desc": "预测天气"},
        {"name": "推演", "id": "deduction", "desc": "推算过往"},
    ]
    result = build_messages("你是诸葛亮", [], "你好", skills=skills)
    prompt = result[0]["content"]
    assert "观星" in prompt
    assert "推演" not in prompt
