from __future__ import annotations

import json
import subprocess
from pathlib import Path

VIDEO_URL = "https://youtu.be/3K_jl0kDioY?si=KmhQEJA-qn4L7zQn"
SCRIPT = Path("src/spike/spike_02_transcript_extraction/transcript_extractor.py")


def test_transcript_extraction_does_not_error_for_known_video(tmp_path: Path) -> None:
    out_file = tmp_path / "transcript.json"

    result = subprocess.run(
        [
            "uv",
            "run",
            "python",
            str(SCRIPT),
            "--video",
            VIDEO_URL,
            "--languages",
            "ta,en",
            "--format",
            "json",
            "--out",
            str(out_file),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, f"Expected non-error execution. stderr={result.stderr}"
    assert out_file.exists(), f"Expected transcript file to exist. stdout={result.stdout}"

    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert payload["video_id"] == "3K_jl0kDioY"
    assert payload["status"] in {"ok", "unavailable"}
    assert "segments" in payload and "stats" in payload
