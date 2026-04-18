"""新闻工具：调用百度热搜 API 获取热门新闻。"""

import logging

import httpx

from app.tools.config import ToolsConfig

logger = logging.getLogger(__name__)


async def query_news(config: ToolsConfig | None = None) -> str:
    """获取当前百度热搜 Top 5。

    Args:
        config: 工具配置，默认自动加载。

    Returns:
        格式化的热搜文本，或错误提示。
    """
    if config is None:
        config = ToolsConfig()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(config.news_api_url)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as e:
        logger.warning("News API request failed: %s", e)
        return "新闻查询暂时不可用，请稍后再试。"

    if data.get("code") != 200 or not data.get("data"):
        logger.warning("News API unexpected response: %s", data)
        return "新闻查询暂时不可用，请稍后再试。"

    items = data["data"][:5]
    lines = [f"{i + 1}. {item['title']}" for i, item in enumerate(items)]
    return "\n".join(lines)
