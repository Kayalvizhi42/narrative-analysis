from __future__ import annotations

import argparse

from qdrant_client import QdrantClient
from qdrant_client.http import models

from src.spike.common.config import get_env


def ensure_collection(client: QdrantClient, collection: str, size: int = 768) -> None:
    client.recreate_collection(
        collection_name=collection,
        vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Qdrant spike for transcript chunk vectors")
    parser.add_argument("--size", type=int, default=768)
    args = parser.parse_args()

    url = get_env("QDRANT_URL", "http://localhost:6333")
    collection = get_env("QDRANT_COLLECTION", "transcript_chunks")

    client = QdrantClient(url=url)
    ensure_collection(client, collection, size=args.size)
    print(f"Collection ready: {collection} (size={args.size})")


if __name__ == "__main__":
    main()
