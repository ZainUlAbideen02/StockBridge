from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "StockBridge API"
    app_env: str = "development"
    app_version: str = "0.1.0"
    mongodb_uri: str | None = None
    mongodb_db_name: str = "stockbridge"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    jwt_secret: str | None = None
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30
    retail_data_path: str | None = None
    retail_dataset_version: str = "uci-online-retail-ii"

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
