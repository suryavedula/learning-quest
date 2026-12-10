from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str | None = None
    openai_model: str | None = None
    app_password_hash: str | None = None
    app_password: str | None = None  # simpler alternative to the hash, set as a host secret
    session_secret: str
    database_url: str = "sqlite:///./quest.db"
    tz: str = "Europe/Zurich"


@lru_cache
def get_settings() -> Settings:
    return Settings()
