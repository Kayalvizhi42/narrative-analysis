from __future__ import annotations

from env import Settings, get_settings


def get_env(name: str, default: str | None = None) -> str:
    return get_settings().get(name, default)


def get_database_url() -> str:
    settings = get_settings()
    if settings.database_url:
        return settings.database_url

    return (
        "postgresql+psycopg://"
        f"{settings.postgres_user}:{settings.postgres_password}"
        f"@{settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}"
    )


__all__ = ["Settings", "get_database_url", "get_env", "get_settings"]
