from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import requests
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter
from yt_dlp import YoutubeDL

VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(video: str) -> str:
    candidate = video.strip()
    if VIDEO_ID_PATTERN.match(candidate):
        return candidate

    parsed = urlparse(candidate)

    if parsed.netloc in {"youtu.be", "www.youtu.be"}:
        vid = parsed.path.strip("/").split("/")[0]
        if VIDEO_ID_PATTERN.match(vid):
            return vid

    if parsed.netloc in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        if parsed.path == "/watch":
            q = parse_qs(parsed.query)
            vid = q.get("v", [""])[0]
            if VIDEO_ID_PATTERN.match(vid):
                return vid

        if parsed.path.startswith("/shorts/"):
            vid = parsed.path.split("/shorts/")[1].split("/")[0]
            if VIDEO_ID_PATTERN.match(vid):
                return vid

        if parsed.path.startswith("/live/"):
            vid = parsed.path.split("/live/")[1].split("/")[0]
            if VIDEO_ID_PATTERN.match(vid):
                return vid

    raise ValueError(f"Could not parse a valid YouTube video ID from: {video}")


def fetch_transcript_youtube_api(video_id: str, languages: list[str]) -> list[dict]:
    return YouTubeTranscriptApi.get_transcript(video_id, languages=languages)


def _vtt_timestamp_to_seconds(ts: str) -> float:
    hms, ms = ts.split(".")
    parts = hms.split(":")
    if len(parts) == 3:
        h, m, s = parts
    elif len(parts) == 2:
        h, m, s = "0", parts[0], parts[1]
    else:
        return 0.0
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def _parse_vtt_to_transcript(vtt_text: str) -> list[dict]:
    transcript: list[dict] = []
    blocks = [b.strip() for b in vtt_text.split("\n\n") if b.strip()]
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue

        time_idx = 0
        if "-->" not in lines[0] and len(lines) > 1 and "-->" in lines[1]:
            time_idx = 1
        if "-->" not in lines[time_idx]:
            continue

        times = lines[time_idx].split("-->")
        if len(times) != 2:
            continue

        start_str = times[0].strip().replace(",", ".")
        end_str = times[1].strip().split(" ")[0].replace(",", ".")

        try:
            start = _vtt_timestamp_to_seconds(start_str)
            end = _vtt_timestamp_to_seconds(end_str)
        except Exception:
            continue

        text_lines = lines[time_idx + 1 :]
        text_value = " ".join(text_lines).strip()
        text_value = re.sub(r"<[^>]+>", "", text_value)
        if not text_value:
            continue

        transcript.append(
            {
                "text": text_value,
                "start": start,
                "duration": max(end - start, 0.0),
            }
        )
    return transcript


def _parse_json3_to_transcript(payload: dict) -> list[dict]:
    transcript: list[dict] = []
    for ev in payload.get("events", []):
        segs = ev.get("segs")
        if not segs:
            continue
        text_value = "".join(seg.get("utf8", "") for seg in segs).strip()
        if not text_value:
            continue
        start = float(ev.get("tStartMs", 0)) / 1000.0
        duration = float(ev.get("dDurationMs", 0)) / 1000.0
        transcript.append({"text": text_value, "start": start, "duration": duration})
    return transcript


def _choose_caption_track(info: dict, languages: list[str]) -> tuple[dict, str] | tuple[None, None]:
    subtitles = info.get("subtitles") or {}
    automatic = info.get("automatic_captions") or {}

    def pick(container: dict, lang: str):
        tracks = container.get(lang)
        if tracks:
            return tracks, lang
        for key, value in container.items():
            if key.startswith(lang):
                return value, key
        return None, None

    for lang in languages:
        tracks, selected_lang = pick(subtitles, lang)
        if tracks:
            return {"tracks": tracks, "source": "yt_dlp_subtitles"}, selected_lang

    for lang in languages:
        tracks, selected_lang = pick(automatic, lang)
        if tracks:
            return {"tracks": tracks, "source": "yt_dlp_automatic_captions"}, selected_lang

    return None, None


def fetch_transcript_yt_dlp(video_id: str, languages: list[str]) -> tuple[list[dict], str, str]:
    url = f"https://www.youtube.com/watch?v={video_id}"
    opts = {
        "quiet": True,
        "skip_download": True,
        "writesubtitles": False,
        "writeautomaticsub": False,
        "nocheckcertificate": True,
    }
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    selected, selected_lang = _choose_caption_track(info, languages)
    if not selected:
        raise RuntimeError("No subtitle/auto-caption tracks available via yt-dlp")

    tracks = selected["tracks"]
    source = selected["source"]

    preferred_ext = ["json3", "vtt", "srv3", "ttml"]
    track = None
    for ext in preferred_ext:
        track = next((t for t in tracks if t.get("ext") == ext and t.get("url")), None)
        if track:
            break

    if not track:
        track = next((t for t in tracks if t.get("url")), None)
    if not track:
        raise RuntimeError("No downloadable caption URL found in selected track")

    resp = requests.get(track["url"], timeout=30)
    resp.raise_for_status()

    ext = track.get("ext", "")
    if ext == "json3":
        transcript = _parse_json3_to_transcript(resp.json())
    else:
        transcript = _parse_vtt_to_transcript(resp.text)

    if not transcript:
        raise RuntimeError("Parsed caption track is empty")

    return transcript, selected_lang, source


def build_payload(
    video_id: str,
    languages: list[str],
    transcript: list[dict],
    language_returned: str | None,
    source: str,
    status: str = "ok",
    reason: str | None = None,
) -> dict:
    char_count = sum(len(seg.get("text", "")) for seg in transcript)

    payload = {
        "status": status,
        "video_id": video_id,
        "source": source,
        "languages_requested": languages,
        "language_returned": language_returned,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "segments": [
            {
                "start": seg.get("start", 0.0),
                "duration": seg.get("duration", 0.0),
                "text": seg.get("text", ""),
            }
            for seg in transcript
        ],
        "stats": {
            "segment_count": len(transcript),
            "char_count": char_count,
        },
    }
    if reason:
        payload["reason"] = reason
    return payload


def default_output_path(video_id: str) -> Path:
    return Path("src/spike/data/transcripts") / f"{video_id}.json"


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract transcript for a YouTube video")
    parser.add_argument("--video", required=True, help="YouTube video URL or 11-char video ID")
    parser.add_argument("--languages", default="ta,en", help="Comma-separated language priority list")
    parser.add_argument("--format", choices=["json", "text"], default="json")
    parser.add_argument("--out", default=None, help="Output path for JSON format")
    args = parser.parse_args()

    languages = [x.strip() for x in args.languages.split(",") if x.strip()]

    try:
        video_id = extract_video_id(args.video)
    except Exception as exc:
        print(
            json.dumps(
                {
                    "status": "error",
                    "reason": "video_id_parse_failed",
                    "detail": str(exc),
                },
                ensure_ascii=False,
                indent=2,
            ),
            file=sys.stderr,
        )
        raise SystemExit(1)

    transcript: list[dict] = []
    source = "youtube_transcript_api"
    language_returned = None

    try:
        transcript = fetch_transcript_youtube_api(video_id, languages)
        language_returned = languages[0] if languages else None
    except Exception:
        try:
            transcript, language_returned, source = fetch_transcript_yt_dlp(video_id, languages)
        except Exception as exc:
            payload = build_payload(
                video_id=video_id,
                languages=languages,
                transcript=[],
                language_returned=None,
                source="none",
                status="unavailable",
                reason=str(exc),
            )
            if args.format == "text":
                print("Transcript unavailable.")
                return
            out_path = Path(args.out) if args.out else default_output_path(video_id)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Transcript unavailable. JSON written: {out_path}")
            return

    if args.format == "text":
        print(TextFormatter().format_transcript(transcript))
        return

    payload = build_payload(
        video_id=video_id,
        languages=languages,
        transcript=transcript,
        language_returned=language_returned,
        source=source,
    )
    out_path = Path(args.out) if args.out else default_output_path(video_id)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Transcript JSON written: {out_path}")


if __name__ == "__main__":
    main()
