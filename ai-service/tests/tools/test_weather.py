from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.tools.weather import query_weather


@pytest.mark.asyncio
async def test_weather_returns_formatted_text():
    """正常返回天气格式化文本"""
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "status": "1",
        "lives": [{
            "province": "北京",
            "city": "北京市",
            "weather": "晴",
            "temperature_float": "25.0",
            "winddirection": "东北",
            "windpower": "3",
            "humidity": "40",
            "reporttime": "2026-04-18 14:00:00",
        }],
    }
    mock_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.weather.httpx.AsyncClient", return_value=mock_client):
        result = await query_weather("北京")

    assert "北京市" in result
    assert "晴" in result
    assert "25.0°C" in result


@pytest.mark.asyncio
async def test_weather_unknown_city():
    """未知城市返回提示"""
    result = await query_weather("火星")
    assert "未找到" in result


@pytest.mark.asyncio
async def test_weather_api_failure():
    """API 失败返回提示"""
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=httpx.HTTPError("timeout"))
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.weather.httpx.AsyncClient", return_value=mock_client):
        result = await query_weather("北京")

    assert "不可用" in result
