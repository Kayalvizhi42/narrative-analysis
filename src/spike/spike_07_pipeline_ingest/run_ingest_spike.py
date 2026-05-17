from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from youtube_transcript_api import YouTubeTranscriptApi

from src.spike.common.config import get_env
from src.spike.common.db import get_engine

YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"


def discover_videos(channel_id: str, max_results: int, hours_back: int) -> list[dict[str, Any]]:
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
    return resp.json().get("items", [])


def chunk_transcript(transcript: list[dict[str, Any]], max_chars: int = 700) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    bucket_text: list[str] = []
    start_sec = None
    duration = 0.0
    idx = 0

    for row in transcript:
        txt = row.get("text", "").strip()
        if not txt:
            continue
        if start_sec is None:
            start_sec = float(row.get("start", 0.0))
        duration += float(row.get("duration", 0.0))
        bucket_text.append(txt)

        if sum(len(x) for x in bucket_text) >= max_chars:
            chunks.append(
                {
                    "chunk_index": idx,
                    "start_sec": start_sec,
                    "duration_sec": duration,
                    "text": " ".join(bucket_text),
                }
            )
            idx += 1
            bucket_text = []
            start_sec = None
            duration = 0.0

    if bucket_text:
        chunks.append(
            {
                "chunk_index": idx,
                "start_sec": start_sec or 0.0,
                "duration_sec": duration,
                "text": " ".join(bucket_text),
            }
        )
    return chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingestion spike")
    parser.add_argument("--channel-id", required=True)
    parser.add_argument("--channel-name", default="Unknown Channel")
    parser.add_argument("--languages", default="ta,en")
    parser.add_argument("--max-results", type=int, default=5)
    parser.add_argument("--hours-back", type=int, default=24)
    args = parser.parse_args()

    model_name = get_env("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
    model = SentenceTransformer(model_name)

    languages = [x.strip() for x in args.languages.split(",") if x.strip()]
    items = discover_videos(args.channel_id, args.max_results, args.hours_back)
    if not items:
        print("No videos found for ingestion window.")
        return

    engine = get_engine()

    with engine.begin() as conn:
        channel_id = conn.execute(
            text(
                """
                INSERT INTO channels (youtube_channel_id, name)
                VALUES (:youtube_channel_id, :name)
                ON CONFLICT (youtube_channel_id)
                DO UPDATE SET name = EXCLUDED.name, updated_at = NOW()
                RETURNING id
                """
            ),
            {"youtube_channel_id": args.channel_id, "name": args.channel_name},
        ).scalar_one()

        for item in items:
            video_id = item["id"]["videoId"]
            sn = item["snippet"]
            published_at = sn.get("publishedAt")
            thumb = (sn.get("thumbnails") or {}).get("high") or (sn.get("thumbnails") or {}).get("default") or {}

            db_video_id = conn.execute(
                text(
                    """
                    INSERT INTO videos (
                      channel_id, youtube_video_id, title, description, published_at, thumbnail_url, ingest_status
                    ) VALUES (
                      :channel_id, :youtube_video_id, :title, :description, :published_at, :thumbnail_url, 'discovered'
                    )
                    ON CONFLICT (youtube_video_id)
                    DO UPDATE SET
                      title = EXCLUDED.title,
                      description = EXCLUDED.description,
                      published_at = EXCLUDED.published_at,
                      thumbnail_url = EXCLUDED.thumbnail_url,
                      updated_at = NOW()
                    RETURNING id
                    """
                ),
                {
                    "channel_id": channel_id,
                    "youtube_video_id": video_id,
                    "title": sn.get("title"),
                    "description": sn.get("description"),
                    "published_at": published_at,
                    "thumbnail_url": thumb.get("url"),
                },
            ).scalar_one()

            try:
                transcript = YouTubeTranscriptApi.get_transcript(video_id, languages=languages)
            except Exception as exc:
                conn.execute(
                    text("UPDATE videos SET ingest_status = 'transcript_unavailable', updated_at = NOW() WHERE id = :id"),
                    {"id": db_video_id},
                )
                print(f"Skip {video_id}: transcript unavailable ({exc})")
                continue

            conn.execute(text("DELETE FROM transcript_chunks WHERE video_id = :video_id"), {"video_id": db_video_id})

            chunks = chunk_transcript(transcript)
            texts = [f"passage: {c['text']}" for c in chunks]
            vectors = model.encode(texts, normalize_embeddings=True)

            for c, v in zip(chunks, vectors):
                conn.execute(
                    text(
                        """
                        INSERT INTO transcript_chunks (
                          video_id, chunk_index, start_sec, duration_sec, text, lang, source_type, embedding
                        ) VALUES (
                          :video_id, :chunk_index, :start_sec, :duration_sec, :text, :lang, 'youtube_caption', :embedding
                        )
                        """
                    ),
                    {
                        "video_id": db_video_id,
                        "chunk_index": c["chunk_index"],
                        "start_sec": c["start_sec"],
                        "duration_sec": c["duration_sec"],
                        "text": c["text"],
                        "lang": languages[0] if languages else "unknown",
                        "embedding": list(map(float, v)),
                    },
                )

            conn.execute(
                text("UPDATE videos SET ingest_status = 'ingested', updated_at = NOW() WHERE id = :id"),
                {"id": db_video_id},
            )
            print(f"Ingested {video_id}: {len(chunks)} chunks")


if __name__ == "__main__":
    main()
