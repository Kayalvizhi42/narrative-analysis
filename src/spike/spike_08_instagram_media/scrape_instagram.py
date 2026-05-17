from __future__ import annotations

import argparse

import requests

from src.spike.common.config import get_settings

SCRAPE_CREATORS_POSTS_URL = "https://api.scrapecreators.com/v2/instagram/user/posts"


def fetch_posts(handle: str) -> dict:
    settings = get_settings()
    if not settings.scrape_creators_api_key:
        raise ValueError("Missing required environment variable: SCRAPE_CREATORS_API_KEY")

    response = requests.get(
        SCRAPE_CREATORS_POSTS_URL,
        params={"handle": handle},
        headers={"x-api-key": settings.scrape_creators_api_key},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Instagram posts for a given handle")
    parser.add_argument("--handle", default="polimernews")
    args = parser.parse_args()

    data = fetch_posts(args.handle)
    print(data)


if __name__ == "__main__":
    main()
