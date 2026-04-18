from __future__ import annotations

import base64
import json
import logging

import websockets

from app.tts.config import TTSConfig

logger = logging.getLogger(__name__)


class TTSError(Exception):
    """TTS 合成异常。"""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class TTSClient:
    """七牛云 WSS TTS 客户端。"""

    def __init__(self, config: TTSConfig) -> None:
        self._config = config

    async def synthesize(self, text: str, voice_type: str) -> bytes:
        """将文本合成为 MP3 音频。"""
        if not text:
            return b""

        url = f"wss://{self._config.base_url}/v1/voice/tts"
        payload = json.dumps({
            "audio": {
                "voice_type": voice_type,
                "encoding": self._config.encoding,
                "speed_ratio": self._config.speed_ratio,
            },
            "request": {
                "text": text,
            },
        })
        headers = {
            "Authorization": f"Bearer {self._config.api_key}",
            "VoiceType": voice_type,
        }

        try:
            async with websockets.connect(url, additional_headers=headers) as ws:
                await ws.send(payload)
                audio = b""
                async for raw in ws:
                    resp = json.loads(raw)
                    data = resp.get("data", "")
                    if data:
                        audio += base64.b64decode(data)
                    if resp.get("sequence", 0) < 0:
                        break
                return audio
        except (OSError, websockets.exceptions.WebSocketException) as e:
            raise TTSError(f"TTS connection failed: {e}", retryable=True) from e
        except Exception as e:
            raise TTSError(f"TTS error: {e}", retryable=False) from e
