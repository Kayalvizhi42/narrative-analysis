# News Narrative Intelligence: System Design (MVP-Oriented)

## 1) Architecture Overview

Pipeline:

`YouTube Monitor -> Transcript Extraction -> Text Chunking -> Embeddings -> Storage -> Retrieval APIs -> Dashboard`

MVP uses batch polling (cron/worker). Later upgrade to event/webhook architecture.

## 2) Core Components

- Backend API: FastAPI
- Worker runtime: Python workers (RQ/Celery/Arq)
- Queue/Broker: Redis (MVP), Kafka/NATS (scale)
- Relational DB: Postgres
- Vector layer: pgvector initially, optional Qdrant
- Object storage: MinIO/S3 for raw transcript/audio artifacts
- Frontend: Next.js + React

## 3) Data Model

Main entities:
- Channel
- Video
- TranscriptChunk
- TopicCluster (later phase)
- NarrativeAnalysis (later phase)
- SentimentSnapshot (later phase)

See SQL in `spike_03_storage_schema/schema.sql`.

## 4) Ingestion Workflow

1. Poll each channel for recent uploads/livestreams.
2. Upsert `videos` metadata.
3. Pull captions/transcript.
4. If not available, enqueue STT fallback job.
5. Chunk transcript by timestamp + length.
6. Generate embeddings.
7. Store chunks + vectors.
8. Mark ingest status.

## 5) API Surface (MVP)

- `POST /channels`
- `GET /channels`
- `POST /ingest/channel/{youtube_channel_id}`
- `GET /videos?channel_id=&status=`
- `GET /videos/{youtube_video_id}/transcript`
- `GET /search/semantic?q=&channel_id=`

## 6) Queue / Event Design

Jobs:
- `channel.poll`
- `video.fetch_metadata`
- `video.fetch_transcript`
- `video.transcribe_fallback`
- `video.embed_chunks`
- `video.index_vectors`

Dead-letter queue for failed transcript/STT jobs.

## 7) Dashboard Wireframe (MVP)

Primary views:
- Live Ingestion Board: channels, last poll, failures
- Video Feed: latest ingested clips with transcript availability
- Transcript Explorer: searchable chunk list
- Semantic Search panel

Later research views:
- Topic clusters timeline
- Cross-channel framing comparison
- Sentiment/emotional trend charts

## 8) Scaling Plan

- Start: Postgres + pgvector on one node
- Scale reads with replicas
- Move vector queries to Qdrant for heavy semantic retrieval
- Partition transcript tables by month
- Use object storage lifecycle policies

## 9) Observability

- Structured JSON logs
- Metrics: ingestion latency, transcript success rate, embedding throughput
- Tracing across monitor -> transcript -> embedding jobs
- Alerts on channel failure rate and queue backlog

## 10) MVP Roadmap

1. Week 1
- Channel monitor
- Transcript extraction
- Postgres schema + Docker

2. Week 2
- Chunking + embeddings + pgvector search endpoint
- Basic ingestion dashboard

3. Week 3
- Topic clustering baseline
- First comparative event page

## 11) Future Enhancements

- Livestream near-real-time transcription
- Speaker diarization
- Multi-platform ingest (X, Instagram, Facebook)
- LLM-based framing classifiers and temporal drift analysis
