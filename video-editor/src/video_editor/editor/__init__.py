"""Editor module: apply brand styles to a clip index and produce an EDL."""

from .cutter import build_cut_decisions
from .editor import apply_style
from .models import CutDecision, EditDecisionList, MusicSelection, Segment, SegmentType
from .scoring import score_clip
from .selector import select_segments
from .sequencer import sequence_segments

__all__ = [
    "CutDecision",
    "EditDecisionList",
    "MusicSelection",
    "Segment",
    "SegmentType",
    "apply_style",
    "build_cut_decisions",
    "score_clip",
    "select_segments",
    "sequence_segments",
]
