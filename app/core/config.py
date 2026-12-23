
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Enterprise AI Sales Assistant"

    database_url: str = (
        "postgresql+psycopg://erp:local_demo@127.0.0.1:55432/erp"
    )

    jwt_secret: str = "CHANGE_THIS_SECRET"

    openrouter_api_key: str | None = None

    openrouter_base_url: str = (
        "https://openrouter.ai/api/v1"
    )

    openrouter_embedding_model: str = (
        "qwen/qwen3-embedding-8b"
    )

    openrouter_chat_model: str = (
        "qwen/qwen3.6-flash"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
