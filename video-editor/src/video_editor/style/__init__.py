"""Style module: structured templates and parser for brand-specific styles."""

from .models import (
    BrandAnchors,
    BrandedElements,
    FootageRules,
    MusicRules,
    OutputSpecs,
    Pacing,
    ShotPriority,
    StructureOptions,
    StyleParseError,
    StyleTemplate,
    Transitions,
)
from .parser import get_default_style, parse_style_file

__all__ = [
    "BrandAnchors",
    "BrandedElements",
    "FootageRules",
    "MusicRules",
    "OutputSpecs",
    "Pacing",
    "ShotPriority",
    "StructureOptions",
    "StyleParseError",
    "StyleTemplate",
    "Transitions",
    "get_default_style",
    "parse_style_file",
]
