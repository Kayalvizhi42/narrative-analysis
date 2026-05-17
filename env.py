from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    scrape_creators_api_key: str = Field(default="", alias="SCRAPE_CREATORS_API_KEY")
    youtube_api_key: str | None = Field(default=None, alias="YOUTUBE_API_KEY")
    database_url: str | None = Field(default=None, alias="DATABASE_URL")
    postgres_host: str = Field(default="localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="narrative", alias="POSTGRES_DB")
    postgres_user: str = Field(default="narrative", alias="POSTGRES_USER")
    postgres_password: str = Field(default="narrative", alias="POSTGRES_PASSWORD")
    embedding_model: str = Field(
        default="intfloat/multilingual-e5-base",
        alias="EMBEDDING_MODEL",
    )
    qdrant_url: str = Field(default="http://localhost:6333", alias="QDRANT_URL")
    qdrant_collection: str = Field(default="transcript_chunks", alias="QDRANT_COLLECTION")

    def get(self, env_name: str, default: str | None = None) -> str:
        for field_name, field_info in self.model_fields.items():
            if field_info.alias != env_name:
                continue

            value = getattr(self, field_name)
            if value is None:
                if default is None:
                    raise ValueError(f"Missing required environment variable: {env_name}")
                return default
            return str(value)

        if default is None:
            raise ValueError(f"Unknown environment variable: {env_name}")
        return default


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
