"""FFmpeg-based render pipeline for the editor."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from .framing import CropOffset, analyze_segment_framing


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
    speed = cut.speed

    input_label = f"[{idx}:v]"
    audio_label = f"[{idx}:a]"

    # Video trim + scale to vertical 9:16 centered crop.
    # When rotation is present, FFmpeg's transpose filter will be applied
    # upstream by the caller; here we work with already-upright dimensions.
    if speed != 1.0:
        v_chain = (
            f"{input_label}trim=start={start}:end={end},setpts=PTS/{speed},"
            "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920:(iw-ow)/2:(ih-oh)/2[v{idx}]"
        )
    else:
        v_chain = (
            f"{input_label}trim=start={start}:end={end},setpts=PTS-STARTPTS,"
            "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920:(iw-ow)/2:(ih-oh)/2[v{idx}]"
        )

    # Audio trim + optional atempo for slow motion.
    if speed != 1.0:
        a_chain = (
            f"{audio_label}atrim=start={start}:end={end},asetpts=PTS-STARTPTS,atempo={speed}[a{idx}]"
        )
    else:
        a_chain = (
            f"{audio_label}atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{idx}]"
        )

    v_chain = v_chain.format(idx=idx)
    a_chain = a_chain.format(idx=idx)

    return v_chain, a_chain


def _rotation_filter(segment, idx: int) -> str | None:
    """Return a transpose filter chain for clips with rotation metadata.

    Real-world Rolling Glide footage encodes vertical 9:16 content inside a
    landscape container (e.g. 3840x2160) and marks rotation=90, but the encoded
    pixels are already upright for vertical viewing. For this project we treat
    the encoded pixels as authoritative and ignore rotation metadata when it
    would rotate an already-upright frame.

    Returns None so the clip is scaled/cropped without transposition.
    """
    return None


def assemble_edit(
    edl,
    output_path: Path | str,
    *,
    music_path: str | None = None,
    logo_path: str | None = None,
    apply_default_lut: bool = True,
    use_videotoolbox: bool = True,
    target_fps: int = 30,
    subject_aware_framing: bool = True,
) -> dict[str, Any]:
    """Render an EditDecisionList to *output_path* using FFmpeg.

    Args:
        edl: The EditDecisionList produced by the editor.
        output_path: Where to write the reference MP4.
        music_path: Optional background music file. If omitted, the edit is
            rendered with a silent audio track (source clip audio is muted).
        logo_path: Optional logo image/animation for persistent overlay.
        apply_default_lut: If True, apply a default Rec.709 LUT to log clips.
        use_videotoolbox: If True, use Apple Silicon VideoToolbox encoding.
        target_fps: Output frame rate (default 30).
        subject_aware_framing: If True, shift the 9:16 crop window per segment
            so detected people stay centered / in frame.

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
    concat_labels: list[str] = []
    pre_filter_labels: list[str] = []

    for idx, cut in enumerate(edl.cuts):
        inputs.extend(["-i", cut.segment.clip.absolute_path])

        # Apply rotation correction before trimming if needed.
        rotation_filter = _rotation_filter(cut.segment, idx)
        if rotation_filter:
            video_input_label = f"[rot{idx}]"
            pre_filter_labels.append(rotation_filter)
        else:
            video_input_label = f"[{idx}:v]"

        segment = cut.segment
        start = segment.source_start_seconds
        end = segment.source_end_seconds
        speed = cut.speed

        # Subject-aware framing: shift the crop window so people stay in frame.
        crop_offset = CropOffset()
        if subject_aware_framing:
            try:
                crop_offset = analyze_segment_framing(segment)
            except Exception:
                # If framing analysis fails for any reason, fall back to center crop.
                crop_offset = CropOffset()

        if crop_offset.offset_x is not None and crop_offset.offset_y is not None:
            crop_expr = f"crop=1080:1920:{crop_offset.offset_x:.1f}:{crop_offset.offset_y:.1f}"
        else:
            crop_expr = "crop=1080:1920:(iw-ow)/2:(ih-oh)/2"

        if speed != 1.0:
            v_chain = (
                f"{video_input_label}trim=start={start}:end={end},setpts=PTS/{speed},"
                f"scale=1080:1920:force_original_aspect_ratio=increase,{crop_expr}[v{{idx}}]"
            )
        else:
            v_chain = (
                f"{video_input_label}trim=start={start}:end={end},setpts=PTS-STARTPTS,"
                f"scale=1080:1920:force_original_aspect_ratio=increase,{crop_expr}[v{{idx}}]"
            )

        video_chains.append(v_chain.format(idx=idx))
        concat_labels.append(f"[v{idx}]")

    # Build video filter graph.
    filter_parts = pre_filter_labels + video_chains
    concat_str = "".join(concat_labels)
    filter_parts.append(
        f"{concat_str}concat=n={len(edl.cuts)}:v=1:a=0[assembled_v]"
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
    # Placeholder: a real LUT would be applied per-segment. For the MVP we
    # simply pass the video through.
    filter_parts.append(f"{final_video_label}null[vout]")

    # Audio: source clips are muted. Use the selected music track if provided,
    # otherwise generate silence.
    edit_duration = edl.duration_seconds
    fade_out_start = max(0.0, edit_duration - 2.0)
    if music_path:
        inputs.extend(["-i", str(music_path)])
        music_idx = len(edl.cuts) + (1 if logo_path else 0)
        filter_parts.append(
            f"[{music_idx}:a]atrim=end={edit_duration},afade=t=out:st={fade_out_start}:d=2.0[aout]"
        )
    else:
        filter_parts.append(
            f"anullsrc=r=48000:cl=stereo=d={edit_duration}[aout]"
        )

    filter_complex = ";".join(filter_parts)

    cmd = [
        ffmpeg,
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map", "[vout]",
        "-map", "[aout]",
    ]

    # Encoding options: 1080 vertical, target fps.
    cmd.extend(["-r", str(target_fps)])
    if use_videotoolbox:
        cmd.extend([
            "-c:v", "h264_videotoolbox",
            "-b:v", "12M",
            "-pix_fmt", "yuv420p",
            "-allow_sw", "1",
        ])
    else:
        cmd.extend([
            "-c:v", "libx264",
            "-crf", "23",
            "-pix_fmt", "yuv420p",
        ])

    cmd.extend([
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_path),
    ])

    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"FFmpeg render failed with exit code {result.returncode}.\n"
            f"stderr:\n{result.stderr}\n"
            f"filter_complex:\n{filter_complex}"
        )

    return {
        "command": cmd,
        "output_path": str(output_path),
        "duration_seconds": edl.duration_seconds,
    }
