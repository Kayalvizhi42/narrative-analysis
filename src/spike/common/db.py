from __future__ import annotations

from sqlalchemy import create_engine

from .config import get_database_url


def get_engine(echo: bool = False):
    return create_engine(get_database_url(), echo=echo, future=True)
