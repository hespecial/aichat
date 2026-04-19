"""推演技能：查询用户上一个交谈的角色。"""

import httpx

from app.tools.config import ToolsConfig


async def query_last_character(
    user_id: int,
    current_character_id: int,
    config: ToolsConfig | None = None,
) -> str:
    """查询用户上一个交谈的角色。

    Args:
        user_id: 用户 ID。
        current_character_id: 当前角色 ID（排除）。
        config: 工具配置。

    Returns:
        格式化的结果文本。
    """
    if config is None:
        config = ToolsConfig()

    url = f"{config.server_url}/internal/v1/last-character"
    params = {
        "userId": user_id,
        "excludeCharacterId": current_character_id,
    }

    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, timeout=5.0)
        resp.raise_for_status()
        data = resp.json()

    character_name = data.get("characterName", "未知")
    character_id = data.get("characterId", 0)
    return f"该用户上一个交谈的角色是「{character_name}」（角色ID: {character_id}）。"
