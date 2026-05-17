from __future__ import annotations

from pathlib import Path

from sqlalchemy import text

from src.spike.common.db import get_engine


def main() -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    sql = schema_path.read_text(encoding="utf-8")
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text(sql))
    print("Schema initialized.")


if __name__ == "__main__":
    main()
