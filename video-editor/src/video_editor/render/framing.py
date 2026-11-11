"""Subject-aware framing helpers for vertical 9:16 output.

The render pipeline scales source clips to fill a 1080x1920 canvas and crops
the overflow.  By default we center-crop, but this module lets us shift the
crop window so that detected people stay in frame.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from video_editor.editor.models import Segment


@dataclass
class CropOffset:
    """Pixel offset for the 1080x1920 crop window on the scaled source.

    ``offset_x`` and ``offset_y`` are expressed in the *scaled* coordinate
    space (after ``scale=1080:1920:force_original_aspect_ratio=increase``).
    A value of ``None`` means "use the default center crop".
    """

    offset_x: float | None = None
    offset_y: float | None = None


# Vertical output dimensions.
OUTPUT_W = 1080
OUTPUT_H = 1920


def _find_ffmpeg() -> str:
    """Return a usable ffmpeg executable path."""
    candidates = ["ffmpeg", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"]
    for candidate in candidates:
        if candidate == "ffmpeg":
            found = shutil.which(candidate)
            if found:
                return found
        elif Path(candidate).exists():
            return candidate
    raise FileNotFoundError("ffmpeg not found on this system")


def _extract_sample_frame(video_path: Path | str, time_seconds: float, output_path: Path | str) -> None:
    """Extract a single PNG frame at *time_seconds* to *output_path*."""
    cmd = [
        _find_ffmpeg(),
        "-y",
        "-ss", str(time_seconds),
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "2",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)


def _detect_people_hog(image_path: Path | str) -> list[tuple[int, int, int, int]]:
    """Return detected person bounding boxes (x, y, w, h) using OpenCV HOG."""
    import cv2  # Imported lazily to keep the module importable without OpenCV.

    img = cv2.imread(str(image_path))
    if img is None:
        return []

    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    # detectMultiScale returns (rects, weights).  winStride/padding chosen for
    # a balance between accuracy and speed on sampled frames.
    rects, _ = hog.detectMultiScale(
        img,
        winStride=(8, 8),
        padding=(8, 8),
        scale=1.05,
    )

    return [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in rects]


def _subject_center_from_detections(
    detections: list[tuple[int, int, int, int]],
    frame_w: int,
    frame_h: int,
) -> tuple[float, float] | None:
    """Return the weighted center of detected bounding boxes.

    Larger boxes contribute more so that the primary subject dominates the
    crop decision.
    """
    if not detections:
        return None

    total_weight = 0.0
    weighted_x = 0.0
    weighted_y = 0.0
    for x, y, w, h in detections:
        area = w * h
        cx = x + w / 2.0
        cy = y + h / 2.0
        weighted_x += cx * area
        weighted_y += cy * area
        total_weight += area

    if total_weight == 0.0:
        return None

    center_x = weighted_x / total_weight
    center_y = weighted_y / total_weight
    return center_x, center_y


def analyze_segment_framing(segment: Segment, num_samples: int = 3) -> CropOffset:
    """Sample *segment* and return a crop offset that keeps people in frame.

    Falls back to center crop when no person is detected or when OpenCV is
    unavailable.
    """
    try:
        import cv2  # noqa: F401
    except ImportError:
        return CropOffset()

    clip_path = Path(segment.clip.absolute_path)
    if not clip_path.exists():
        return CropOffset()

    duration = segment.source_end_seconds - segment.source_start_seconds
    if duration <= 0 or segment.clip.width is None or segment.clip.height is None:
        return CropOffset()

    # Sample evenly across the segment, including the midpoint.
    sample_times = [
        segment.source_start_seconds + duration * (i + 1) / (num_samples + 1)
        for i in range(num_samples)
    ]

    src_w = segment.clip.width
    src_h = segment.clip.height
    scale = max(OUTPUT_W / src_w, OUTPUT_H / src_h)
    scaled_w = src_w * scale
    scaled_h = src_h * scale

    centers: list[tuple[float, float]] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for t in sample_times:
            frame_path = Path(tmpdir) / f"frame_{t:.3f}.png"
            try:
                _extract_sample_frame(clip_path, t, frame_path)
            except subprocess.CalledProcessError:
                continue

            detections = _detect_people_hog(frame_path)
            center = _subject_center_from_detections(detections, src_w, src_h)
            if center is not None:
                centers.append(center)

    if not centers:
        return CropOffset()

    # Average subject center across samples.
    avg_cx = sum(c[0] for c in centers) / len(centers)
    avg_cy = sum(c[1] for c in centers) / len(centers)

    # Convert source-coordinate center to scaled-coordinate crop offset.
    offset_x = avg_cx * scale - OUTPUT_W / 2.0
    offset_y = avg_cy * scale - OUTPUT_H / 2.0

    # Clamp so the crop window stays inside the scaled frame.
    offset_x = max(0.0, min(scaled_w - OUTPUT_W, offset_x))
    offset_y = max(0.0, min(scaled_h - OUTPUT_H, offset_y))

    return CropOffset(offset_x=offset_x, offset_y=offset_y)
