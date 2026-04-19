from pydantic_settings import BaseSettings, SettingsConfigDict


class ToolsConfig(BaseSettings):
    weather_api_url: str = "https://restapi.amap.com/v3/weather/weatherInfo"
    weather_api_key: str = ""
    news_api_url: str = "https://v2.xxapi.cn/api/baiduhot"
    server_url: str = "http://localhost:8000"

    model_config = SettingsConfigDict(
        env_prefix="TOOLS_", env_file=".env", extra="ignore"
    )
