from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.tools.news import query_news


@pytest.mark.asyncio
async def test_news_returns_top5():
    """正常返回 Top 5 格式化文本"""
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "code": 200,
        "data": [
            {"title": "新闻一"},
            {"title": "新闻二"},
            {"title": "新闻三"},
            {"title": "新闻四"},
            {"title": "新闻五"},
        ],
    }
    mock_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.news.httpx.AsyncClient", return_value=mock_client):
        result = await query_news()

    assert "1. 新闻一" in result
    assert "5. 新闻五" in result
    assert len(result.split("\n")) == 5


@pytest.mark.asyncio
async def test_news_api_failure():
    """API 失败返回提示"""
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=httpx.HTTPError("timeout"))
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.news.httpx.AsyncClient", return_value=mock_client):
        result = await query_news()

    assert "不可用" in result
