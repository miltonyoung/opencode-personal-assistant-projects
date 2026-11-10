"""FFprobe-based metadata extraction for video clips."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, cast

FFPROBE_CANDIDATES = [
    "ffprobe",
    "/opt/homebrew/bin/ffprobe",
    "/usr/local/bin/ffprobe",
]


def _find_ffprobe() -> str:
    """Return the path to an ffprobe executable, checking common locations."""
    for candidate in FFPROBE_CANDIDATES:
        if candidate == "ffprobe":
            found = shutil.which(candidate)
            if found:
                return found
        elif Path(candidate).exists():
            return candidate
    raise FileNotFoundError("ffprobe not found on this system")


def _run_ffprobe(video_path: Path) -> dict[str, Any]:
    """Run ffprobe and return the parsed JSON output."""
    ffprobe = _find_ffprobe()
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        str(video_path),
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {video_path}: {result.stderr.strip()}")
    return cast(dict[str, Any], json.loads(result.stdout))


def _parse_fraction(fraction: str) -> float:
    """Convert an FFmpeg fraction like ``30000/1001`` to a float."""
    if "/" in fraction:
        num, denom = fraction.split("/", 1)
        return float(num) / float(denom)
    return float(fraction)


def _find_video_stream(probe_data: dict[str, Any]) -> dict[str, Any] | None:
    """Return the first video stream from ffprobe output, or None."""
    streams = cast(list[dict[str, Any]], probe_data.get("streams", []))
    for stream in streams:
        if stream.get("codec_type") == "video":
            return stream
    return None


def _extract_rotation(stream: dict[str, Any]) -> int:
    """Extract rotation in degrees from stream side_data or tags."""
    for side in stream.get("side_data_list", []):
        if "rotation" in side:
            return int(side["rotation"])
    tags = stream.get("tags", {})
    rotation_tag = tags.get("rotate") or tags.get("rotation")
    if rotation_tag is not None:
        try:
            return int(rotation_tag)
        except ValueError:
            return 0
    return 0


def extract_metadata(video_path: Path | str) -> dict[str, Any]:
    """Return a normalized metadata dict for a video file using ffprobe.

    The returned dict contains:
      - absolute_path
      - duration_seconds
      - width
      - height
      - fps
      - codec
      - pixel_format
      - bitrate_bps
      - rotation
      - has_video_stream
      - probe_metadata (raw ffprobe output)
    """
    video_path = Path(video_path).resolve()
    probe_data = _run_ffprobe(video_path)
    video_stream = _find_video_stream(probe_data)

    if video_stream is None:
        return {
            "absolute_path": str(video_path),
            "duration_seconds": 0.0,
            "width": 0,
            "height": 0,
            "fps": 0.0,
            "codec": "",
            "pixel_format": None,
            "bitrate_bps": None,
            "rotation": 0,
            "has_video_stream": False,
            "probe_metadata": probe_data,
        }

    format_info = probe_data.get("format", {})
    duration_raw = video_stream.get("duration") or format_info.get("duration")
    if duration_raw is None:
        # Audio-only streams often lack a duration field but have a sample count.
        sample_rate_raw = video_stream.get("sample_rate") or format_info.get(
            "sample_rate"
        )
        samples_raw = video_stream.get("samples") or format_info.get("samples")
        if sample_rate_raw and samples_raw:
            duration = float(samples_raw) / float(sample_rate_raw)
        else:
            duration = 0.0
    else:
        duration = float(duration_raw)

    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))

    fps_raw = video_stream.get("r_frame_rate") or video_stream.get("avg_frame_rate")
    fps = _parse_fraction(fps_raw) if fps_raw else 0.0

    codec = video_stream.get("codec_name", "")
    pixel_format = video_stream.get("pix_fmt")
    rotation = _extract_rotation(video_stream)

    bitrate_raw = video_stream.get("bit_rate") or format_info.get("bit_rate")
    bitrate_bps = int(bitrate_raw) if bitrate_raw is not None else None

    return {
        "absolute_path": str(video_path),
        "duration_seconds": duration,
        "width": width,
        "height": height,
        "fps": fps,
        "codec": codec,
        "pixel_format": pixel_format,
        "bitrate_bps": bitrate_bps,
        "rotation": rotation,
        "has_video_stream": True,
        "probe_metadata": probe_data,
    }
