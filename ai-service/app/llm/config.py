from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMConfig(BaseSettings):
    base_url: str = "https://api.qnaigc.com/v1"
    api_key: str
    model: str = "doubao-seed-2.0-pro"
    max_tokens: int = 2048
    temperature: float = 0.7
    max_history: int = 20

    model_config = SettingsConfigDict(env_prefix="LLM_", env_file=".env")
