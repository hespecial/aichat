import os

from app.tts.config import TTSConfig


def test_default_values():
    """TTSConfig 默认值"""
    config = TTSConfig(api_key="test-key")
    assert config.base_url == "qnaigc.com"
    assert config.api_key == "test-key"
    assert config.encoding == "mp3"
    assert config.speed_ratio == 1.0


def test_env_override():
    """环境变量覆盖默认值"""
    os.environ["TTS_BASE_URL"] = "custom.host.com"
    os.environ["TTS_API_KEY"] = "env-key"
    os.environ["TTS_ENCODING"] = "ogg"
    os.environ["TTS_SPEED_RATIO"] = "1.5"
    try:
        config = TTSConfig()
        assert config.base_url == "custom.host.com"
        assert config.api_key == "env-key"
        assert config.encoding == "ogg"
        assert config.speed_ratio == 1.5
    finally:
        del os.environ["TTS_BASE_URL"]
        del os.environ["TTS_API_KEY"]
        del os.environ["TTS_ENCODING"]
        del os.environ["TTS_SPEED_RATIO"]


def test_env_prefix():
    """env_prefix 为 TTS_"""
    assert TTSConfig.model_config["env_prefix"] == "TTS_"
