"""Unicode script detection (no language-ID models)."""
from __future__ import annotations

import unicodedata
from collections import Counter

SCRIPT_RANGES: list[tuple[int, int, str]] = [
    (0x0900, 0x097F, "devanagari"),
    (0xA8E0, 0xA8FF, "devanagari"),
    (0x1CD0, 0x1CFF, "devanagari"),
    (0x0980, 0x09FF, "bengali"),
    (0x0A00, 0x0A7F, "gurmukhi"),
    (0x0A80, 0x0AFF, "gujarati"),
    (0x0B00, 0x0B7F, "odia"),
    (0x0B80, 0x0BFF, "tamil"),
    (0x0C00, 0x0C7F, "telugu"),
    (0x0C80, 0x0CFF, "kannada"),
    (0x0D00, 0x0D7F, "malayalam"),
    (0x0600, 0x06FF, "arabic"),
    (0x0750, 0x077F, "arabic"),
    (0x08A0, 0x08FF, "arabic"),
    (0xFB50, 0xFDFF, "arabic"),
    (0xFE70, 0xFEFF, "arabic"),
    (0x1C50, 0x1C7F, "olchiki"),
    (0xABC0, 0xABFF, "meeteimayek"),
    (0xAAE0, 0xAAFF, "meeteimayek"),
]


def _char_script(ch: str) -> str | None:
    cp = ord(ch)
    if (0x0041 <= cp <= 0x005A) or (0x0061 <= cp <= 0x007A) or (
        0x00C0 <= cp <= 0x024F and cp not in (0x00D7, 0x00F7)
    ):
        return "latin"
    for lo, hi, name in SCRIPT_RANGES:
        if lo <= cp <= hi:
            return name
    return None


def script_counts(text: str) -> dict[str, int]:
    """Count letter characters per script bucket in text."""
    counts: Counter[str] = Counter()
    for ch in text:
        cat = unicodedata.category(ch)
        if not cat or cat[0] not in ("L", "M"):
            continue
        s = _char_script(ch)
        if s is not None:
            counts[s] += 1
    return dict(counts)


def script_of(text: str, mixed_threshold: float = 0.65) -> str:
    """Return dominant Unicode script bucket or 'mixed' when no script reaches threshold."""
    counts = script_counts(text)
    if not counts:
        return "latin"
    total = sum(counts.values())
    top_script, top_count = max(counts.items(), key=lambda kv: (kv[1], kv[0]))
    if len(counts) > 1 and (top_count / total) < mixed_threshold:
        return "mixed"
    return top_script
