CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS channels (
  id BIGSERIAL PRIMARY KEY,
  youtube_channel_id TEXT UNIQUE NOT NULL,
  name TEXT,
  language_hint TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS videos (
  id BIGSERIAL PRIMARY KEY,
  channel_id BIGINT NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
  youtube_video_id TEXT UNIQUE NOT NULL,
  title TEXT,
  description TEXT,
  published_at TIMESTAMPTZ,
  is_live BOOLEAN DEFAULT FALSE,
  thumbnail_url TEXT,
  ingest_status TEXT NOT NULL DEFAULT 'discovered',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS transcript_chunks (
  id BIGSERIAL PRIMARY KEY,
  video_id BIGINT NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
  chunk_index INT NOT NULL,
  start_sec DOUBLE PRECISION,
  duration_sec DOUBLE PRECISION,
  text TEXT NOT NULL,
  lang TEXT,
  source_type TEXT NOT NULL DEFAULT 'youtube_caption',
  embedding vector(768),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE(video_id, chunk_index)
);

CREATE TABLE IF NOT EXISTS ingest_runs (
  id BIGSERIAL PRIMARY KEY,
  channel_id BIGINT REFERENCES channels(id) ON DELETE SET NULL,
  run_type TEXT NOT NULL,
  status TEXT NOT NULL,
  detail JSONB,
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  finished_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_videos_channel_published ON videos(channel_id, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_video ON transcript_chunks(video_id, chunk_index);
CREATE INDEX IF NOT EXISTS idx_transcript_chunks_embedding_cosine
  ON transcript_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
