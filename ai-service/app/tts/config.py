from pydantic_settings import BaseSettings, SettingsConfigDict


class TTSConfig(BaseSettings):
    base_url: str = "openai.qiniu.com"
    api_key: str
    encoding: str = "mp3"
    speed_ratio: float = 1.0

    model_config = SettingsConfigDict(
        env_prefix="TTS_", env_file=".env", extra="ignore"
    )
