from app.tools.registry import get_tools_definitions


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
