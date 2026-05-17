# Spike Workspace: News Narrative Intelligence

This folder contains focused Python spikes for Phase 1: **data extraction + storage**.

## Spikes

1. `spike_01_channel_monitor`
- Monitor YouTube channels for recent uploads/livestreams.

2. `spike_02_transcript_extraction`
- Pull transcript/captions for a video.
- Preferred path: YouTube captions/transcript API.
- Fallback to STT is deferred to next spike.

3. `spike_03_storage_schema`
- Postgres schema for channel/video/transcript/embedding metadata.

4. `spike_04_postgres_docker`
- Local Dockerized Postgres + pgvector with mountable volume.

5. `spike_05_vector_store`
- Qdrant local usage spike (optional if you stay with pgvector initially).

6. `spike_06_embeddings`
- Generate multilingual embeddings for transcript chunks.

7. `spike_07_pipeline_ingest`
- End-to-end mini pipeline: channel -> videos -> transcript -> chunks -> embeddings -> Postgres.

## Quick Start (uv)

1. Copy env:
```bash
cp src/spike/.env.example src/spike/.env
```

2. Sync dependencies:
```bash
uv sync
```

3. Run transcript spike:
```bash
uv run python src/spike/spike_02_transcript_extraction/transcript_extractor.py \
  --video "https://www.youtube.com/watch?v=dQw4w9WgXcQ" \
  --languages ta,en \
  --format json
```

4. Optional: text output mode
```bash
uv run python src/spike/spike_02_transcript_extraction/transcript_extractor.py \
  --video dQw4w9WgXcQ \
  --languages ta,en \
  --format text
```

## Transcript Output Contract (JSON)

Saved by default to:
- `src/spike/data/transcripts/<video_id>.json`

Top-level keys:
- `video_id`
- `source`
- `languages_requested`
- `language_returned`
- `fetched_at`
- `segments` (`start`, `duration`, `text`)
- `stats` (`segment_count`, `char_count`)

## Troubleshooting

- Some videos have no public captions/transcripts.
- Region-restricted or age-restricted videos may fail transcript fetch.
- Auto-generated caption availability differs by channel/video/language.

## Notes

- This is intentionally experimental and built for fast iteration.
- You can start with **Postgres + pgvector only** and introduce Qdrant later.
- Tamil + English transcript support depends on available captions/transcripts.
