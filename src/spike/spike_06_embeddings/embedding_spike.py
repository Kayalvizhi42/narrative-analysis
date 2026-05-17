from __future__ import annotations

import argparse

from sentence_transformers import SentenceTransformer

from src.spike.common.config import get_env


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate multilingual embeddings")
    parser.add_argument("--text", required=True)
    args = parser.parse_args()

    model_name = get_env("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
    model = SentenceTransformer(model_name)

    # E5 models perform best with 'query:' / 'passage:' prefixes.
    vector = model.encode([f"passage: {args.text}"], normalize_embeddings=True)[0]
    print(f"Embedding length: {len(vector)}")
    print(f"Head: {vector[:8]}")


if __name__ == "__main__":
    main()
