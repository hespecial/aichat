from unittest.mock import AsyncMock, patch

import pytest

from app.tools.registry import execute_tool, get_tools_definitions, set_tool_context


def test_get_tools_definitions_filters_by_skill_ids():
    defs = get_tools_definitions(["weather"])
    assert len(defs) == 1
    assert defs[0]["function"]["name"] == "weather"


def test_get_tools_definitions_both():
    defs = get_tools_definitions(["weather", "news"])
    assert len(defs) == 2


def test_get_tools_definitions_empty_list():
    assert get_tools_definitions([]) == []


def test_get_tools_definitions_unknown_id():
    assert get_tools_definitions(["unknown"]) == []


def test_get_tools_definitions_includes_deduction():
    defs = get_tools_definitions(["weather", "deduction"])
    assert len(defs) == 2
    names = [d["function"]["name"] for d in defs]
    assert "deduction" in names


def test_get_tools_definitions_all_three():
    defs = get_tools_definitions(["weather", "news", "deduction"])
    assert len(defs) == 3


@pytest.mark.asyncio
async def test_execute_tool_deduction():
    set_tool_context(user_id=1, current_character_id=3)
    with patch("app.tools.registry.deduction") as mock_deduction:
        mock_deduction.query_last_character = AsyncMock(return_value="上一个角色是李白")
        result = await execute_tool("deduction", {})
        assert result == "上一个角色是李白"
        mock_deduction.query_last_character.assert_called_once_with(1, 3)
