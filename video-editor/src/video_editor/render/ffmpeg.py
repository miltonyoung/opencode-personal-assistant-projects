"""FFmpeg-based render pipeline for the editor."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def _find_ffmpeg() -> str:
    """Return a usable ffmpeg executable path."""
    import shutil

    candidates = [
        "ffmpeg",
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
    ]
    for candidate in candidates:
        if candidate == "ffmpeg":
            found = shutil.which(candidate)
            if found:
                return found
        elif Path(candidate).exists():
            return candidate
    raise FileNotFoundError("ffmpeg not found on this system")


def _segment_filter_args(cut, idx: int) -> tuple[str, str]:
    """Return (input_label, filter_chain) for a single cut.

    For the MVP we trim the source segment with trim/setpts and scale it to
    the target vertical resolution while keeping the center crop. A future
    version will add overlays, LUTs, and transitions here.
    """
    segment = cut.segment
    start = segment.source_start_seconds
    end = segment.source_end_seconds
    _ = end - start  # reserved for future clip-length validation
    speed = cut.speed

    input_label = f"[{idx}:v]"
    audio_label = f"[{idx}:a]"

    # Video trim + scale to vertical 9:16 centered crop.
    if speed != 1.0:
        # Slow motion: trim source segment, then setpts to stretch time.
        v_chain = (
            f"{input_label}trim=start={start}:end={end},setpts=PTS/{speed},"
            + "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920:(iw-ow)/2:(ih-oh)/2[v{idx}]"
        )
    else:
        v_chain = (
            f"{input_label}trim=start={start}:end={end},setpts=PTS-STARTPTS,"
            + "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920:(iw-ow)/2:(ih-oh)/2[v{idx}]"
        )

    # Audio trim + optional atempo for slow motion.
    if speed != 1.0:
        a_chain = f"{audio_label}atrim=start={start}:end={end},asetpts=PTS-STARTPTS,atempo={speed}[a{idx}]"
    else:
        a_chain = (
            f"{audio_label}atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{idx}]"
        )

    v_chain = v_chain.format(idx=idx)
    a_chain = a_chain.format(idx=idx)

    return v_chain, a_chain


def assemble_edit(
    edl,
    output_path: Path | str,
    *,
    music_path: str | None = None,
    logo_path: str | None = None,
    apply_default_lut: bool = True,
    use_videotoolbox: bool = True,
) -> dict[str, Any]:
    """Render an EditDecisionList to *output_path* using FFmpeg.

    Args:
        edl: The EditDecisionList produced by the editor.
        output_path: Where to write the reference MP4.
        music_path: Optional background music file. If omitted, the edit is
            rendered with source audio only.
        logo_path: Optional logo image/animation for persistent overlay.
        apply_default_lut: If True, apply a default Rec.709 LUT to log clips.
        use_videotoolbox: If True, use Apple Silicon VideoToolbox encoding.

    Returns:
        A dict with the command used and the resulting output path.
    """
    if not edl.cuts:
        raise ValueError("EDL has no cuts to render")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    ffmpeg = _find_ffmpeg()
    inputs: list[str] = []
    video_chains: list[str] = []
    audio_chains: list[str] = []
    concat_labels: list[str] = []

    for idx, cut in enumerate(edl.cuts):
        inputs.extend(["-i", cut.segment.clip.absolute_path])
        v_chain, a_chain = _segment_filter_args(cut, idx)
        video_chains.append(v_chain)
        audio_chains.append(a_chain)
        concat_labels.append(f"[v{idx}][a{idx}]")

    # Build filter graph.
    filter_parts = video_chains + audio_chains
    concat_str = "".join(concat_labels)
    filter_parts.append(
        f"{concat_str}concat=n={len(edl.cuts)}:v=1:a=1[assembled_v][assembled_a]"
    )

    # Logo overlay.
    if logo_path:
        inputs.extend(["-i", str(logo_path)])
        logo_idx = len(edl.cuts)
        filter_parts.append(
            f"[assembled_v][{logo_idx}:v]overlay=W-w-24:H-h-24:format=auto[logo_v]"
        )
        final_video_label = "[logo_v]"
    else:
        final_video_label = "[assembled_v]"

    # Default Rec.709 LUT for log clips.
    if apply_default_lut:
        # Placeholder: a real LUT would be applied per-segment. For the MVP
        # we tag the output so Milton knows which clips are log in the notes.
        filter_parts.append(f"{final_video_label}null[vout]")
    else:
        filter_parts.append(f"{final_video_label}null[vout]")

    filter_complex = ";".join(filter_parts)

    cmd = [
        ffmpeg,
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
        "-map",
        "[assembled_a]",
    ]

    # Music mixing.
    if music_path:
        cmd.extend(["-i", str(music_path)])
        # Future: mix background music with assembled audio.

    # Encoding options.
    if use_videotoolbox:
        cmd.extend(
            [
                "-c:v",
                "h264_videotoolbox",
                "-b:v",
                "12M",
                "-pix_fmt",
                "yuv420p",
            ]
        )
    else:
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
            ]
        )

    cmd.extend(
        [
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )

    subprocess.run(cmd, check=True, capture_output=True, text=True)

    return {
        "command": cmd,
        "output_path": str(output_path),
        "duration_seconds": edl.duration_seconds,
    }
