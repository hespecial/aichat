from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.tools.deduction import query_last_character


@pytest.mark.asyncio
async def test_deduction_returns_character_name():
    """成功查询上一个角色"""
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"characterId": 2, "characterName": "李白"}
    mock_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.deduction.httpx.AsyncClient", return_value=mock_client):
        result = await query_last_character(1, 3)

    assert "李白" in result
    assert "2" in result
    mock_client.get.assert_called_once()
    call_args = mock_client.get.call_args
    assert call_args[1]["params"]["userId"] == 1
    assert call_args[1]["params"]["excludeCharacterId"] == 3


@pytest.mark.asyncio
async def test_deduction_api_failure():
    """API 请求失败时抛出异常"""
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(side_effect=Exception("connection refused"))
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.deduction.httpx.AsyncClient", return_value=mock_client):
        with pytest.raises(Exception, match="connection refused"):
            await query_last_character(1, 3)


@pytest.mark.asyncio
async def test_deduction_uses_custom_config():
    """使用自定义 config 的 server_url"""
    from app.tools.config import ToolsConfig

    config = ToolsConfig(server_url="http://custom-host:9000")

    mock_resp = MagicMock()
    mock_resp.json.return_value = {"characterId": 5, "characterName": "孙悟空"}
    mock_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)

    with patch("app.tools.deduction.httpx.AsyncClient", return_value=mock_client):
        result = await query_last_character(1, 3, config=config)

    assert "孙悟空" in result
    call_url = mock_client.get.call_args[0][0]
    assert call_url.startswith("http://custom-host:9000")
