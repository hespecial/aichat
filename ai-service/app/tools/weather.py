"""天气工具：调用高德天气 API 查询实时天气。"""

import logging

import httpx

from app.tools.city_adcode import resolve_adcode
from app.tools.config import ToolsConfig

logger = logging.getLogger(__name__)


async def query_weather(city: str, config: ToolsConfig | None = None) -> str:
    """查询指定城市的实时天气。

    Args:
        city: 城市名称，如"北京"、"上海市"。
        config: 工具配置，默认自动加载。

    Returns:
        格式化的天气文本，或错误提示。
    """
    if config is None:
        config = ToolsConfig()

    adcode = resolve_adcode(city)
    if adcode is None:
        return f"未找到城市「{city}」的天气信息，请尝试使用完整的城市名称。"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                config.weather_api_url,
                params={"key": config.weather_api_key, "city": adcode},
            )
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as e:
        logger.warning("Weather API request failed: %s", e)
        return "天气查询暂时不可用，请稍后再试。"

    if data.get("status") != "1" or not data.get("lives"):
        logger.warning("Weather API unexpected response: %s", data)
        return "天气查询暂时不可用，请稍后再试。"

    live = data["lives"][0]
    return (
        f"{live['province']}{live['city']}，"
        f"{live['weather']}，"
        f"{live['temperature_float']}°C，"
        f"{live['winddirection']}风 {live['windpower']}级，"
        f"湿度 {live['humidity']}%，"
        f"数据更新时间 {live['reporttime']}"
    )
