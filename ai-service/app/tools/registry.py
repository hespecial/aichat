"""工具注册表：管理 OpenAI tools 定义和工具执行分发。"""

from app.tools import news, weather


def get_tools_definitions(skill_ids: list[str]) -> list[dict]:
    """根据角色的技能 ID 列表返回对应的 OpenAI tools 定义。

    Args:
        skill_ids: 技能 ID 列表，如 ["weather", "news"]。

    Returns:
        OpenAI tools 参数格式的列表。
    """
    all_tools: dict[str, dict] = {
        "weather": {
            "type": "function",
            "function": {
                "name": "weather",
                "description": "查询指定城市的实时天气信息。当用户询问天气相关问题时使用此技能。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称，如北京、上海、成都",
                        }
                    },
                    "required": ["city"],
                },
            },
        },
        "news": {
            "type": "function",
            "function": {
                "name": "news",
                "description": "获取当前的热门新闻榜单。当用户询问热点、新闻相关问题时使用此技能。",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": [],
                },
            },
        },
    }

    return [all_tools[sid] for sid in skill_ids if sid in all_tools]


async def execute_tool(name: str, arguments: dict) -> str:
    """执行工具调用。

    Args:
        name: 工具名称，如 "weather" 或 "news"。
        arguments: 工具参数，如 {"city": "北京"}。

    Returns:
        工具执行结果文本。

    Raises:
        ValueError: 未知工具名。
    """
    if name == "weather":
        return await weather.query_weather(arguments["city"])
    if name == "news":
        return await news.query_news()
    raise ValueError(f"Unknown tool: {name}")
