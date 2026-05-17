from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download images referenced by an Instagram profile feed payload."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("src/data/polimernews.json"),
        help="Path to the Instagram JSON payload.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("src/data/polimernews_images"),
        help="Directory where downloaded images will be stored.",
    )
    parser.add_argument(
        "--include-clips-covers",
        action="store_true",
        help="Also download cover images for clip/video posts.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Maximum number of posts to download.",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip files that already exist locally.",
    )
    return parser.parse_args()


def load_payload(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def pick_best_candidate(item: dict) -> dict | None:
    image_versions = item.get("image_versions2") or {}
    candidates = image_versions.get("candidates") or []
    if not candidates:
        return None
    return max(candidates, key=lambda c: (c.get("width", 0) * c.get("height", 0), c.get("width", 0)))


def infer_extension(url: str, content_type: str | None) -> str:
    if content_type:
        ext = mimetypes.guess_extension(content_type.split(";")[0].strip())
        if ext:
            return ext

    path = urlparse(url).path
    suffix = Path(path).suffix
    if suffix:
        return suffix

    return ".jpg"


def iter_download_targets(payload: dict, include_clips_covers: bool) -> list[dict]:
    targets: list[dict] = []
    for index, item in enumerate(payload.get("items") or [], start=1):
        media_type = item.get("media_type")
        product_type = item.get("product_type")

        is_image_post = media_type == 1
        is_clip = media_type == 2 or product_type == "clips"

        if not is_image_post and not (include_clips_covers and is_clip):
            continue

        candidate = pick_best_candidate(item)
        if not candidate or not candidate.get("url"):
            continue

        targets.append(
            {
                "index": index,
                "pk": item.get("pk", "unknown"),
                "code": item.get("code", "unknown"),
                "media_type": media_type,
                "product_type": product_type,
                "url": candidate["url"],
                "width": candidate.get("width"),
                "height": candidate.get("height"),
            }
        )
    return targets


def build_filename(target: dict, ext: str) -> str:
    prefix = "clip-cover" if target.get("product_type") == "clips" else "image-post"
    return f"{target['index']:02d}_{prefix}_{target['pk']}_{target['code']}{ext}"


def download_file(url: str, destination: Path) -> tuple[int, str | None]:
    request = Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0 Safari/537.36"
            )
        },
    )
    with urlopen(request, timeout=60) as response:
        content_type = response.headers.get("Content-Type")
        data = response.read()

    destination.write_bytes(data)
    return len(data), content_type


def main() -> int:
    args = parse_args()
    payload = load_payload(args.input)
    targets = iter_download_targets(payload, include_clips_covers=args.include_clips_covers)

    if args.limit is not None:
        targets = targets[: args.limit]

    if not targets:
        print("No matching image targets found.", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)

    downloaded = 0
    skipped = 0

    for target in targets:
        provisional_name = build_filename(target, ".jpg")
        provisional_path = args.output_dir / provisional_name

        if args.skip_existing and provisional_path.exists():
            print(f"skip {provisional_path.name}")
            skipped += 1
            continue

        try:
            size_bytes, content_type = download_file(target["url"], provisional_path)
        except (HTTPError, URLError, TimeoutError) as exc:
            print(f"error {target['code']}: {exc}", file=sys.stderr)
            continue

        ext = infer_extension(target["url"], content_type)
        final_name = build_filename(target, ext)
        final_path = args.output_dir / final_name
        if final_path != provisional_path:
            provisional_path.rename(final_path)

        print(
            f"saved {final_path.name} "
            f"({target.get('width')}x{target.get('height')}, {size_bytes} bytes)"
        )
        downloaded += 1

    print(f"done: downloaded={downloaded} skipped={skipped} total_targets={len(targets)}")
    return 0 if downloaded else 1


if __name__ == "__main__":
    raise SystemExit(main())
