from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

import requests

from src.spike.common.config import get_env

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"


def fetch_recent_videos(channel_id: str, max_results: int = 10, hours_back: int = 24):
    api_key = get_env("YOUTUBE_API_KEY")
    published_after = (datetime.now(timezone.utc) - timedelta(hours=hours_back)).isoformat()

    params = {
        "key": api_key,
        "channelId": channel_id,
        "part": "snippet",
        "order": "date",
        "maxResults": max_results,
        "publishedAfter": published_after,
        "type": "video",
    }
    resp = requests.get(YOUTUBE_SEARCH_URL, params=params, timeout=30)
    resp.raise_for_status()

    data = resp.json()
    return data.get("items", [])


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor recent uploads from a YouTube channel")
    parser.add_argument("--channel-id", required=True)
    parser.add_argument("--max-results", type=int, default=10)
    parser.add_argument("--hours-back", type=int, default=24)
    args = parser.parse_args()

    items = fetch_recent_videos(args.channel_id, args.max_results, args.hours_back)
    if not items:
        print("No recent videos found.")
        return

    for item in items:
        vid = item["id"]["videoId"]
        sn = item["snippet"]
        print(f"{vid} | {sn['publishedAt']} | {sn['title']}")


if __name__ == "__main__":
    main()
