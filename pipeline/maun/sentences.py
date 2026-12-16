"""Script-aware sentence splitting and manipulation heatmap scoring."""
from __future__ import annotations

import re
from typing import Callable

import numpy as np

from pipeline.maun.center import apply_centering
from pipeline.maun.embed import embed
from pipeline.maun.scam_score import ScamScorer
from pipeline.maun.script import script_of

URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
DECIMAL_RE = re.compile(r"(?<=\d)\.(?=\d)")
SPLIT_RE = re.compile(r"[.?!।۔॥\n]+")


def split_sentences(
    text: str,
    *,
    min_tokens: int = 4,
    min_chars: int = 25,
) -> list[dict]:
    """Split text across Indic/Arabic/Latin sentence punctuation while preserving URLs & decimals."""
    if not text or not text.strip():
        return []

    masked = list(text)
    for m in URL_RE.finditer(text):
        for i in range(m.start(), m.end()):
            if masked[i] in ".?!":
                masked[i] = "\x00"
    for m in DECIMAL_RE.finditer(text):
        masked[m.start()] = "\x00"

    masked_str = "".join(masked)
    spans: list[dict] = []
    pos = 0
    for m in SPLIT_RE.finditer(masked_str):
        end = m.end()
        chunk = text[pos:end].strip()
        if chunk:
            c_start = text.find(chunk, pos)
            c_end = c_start + len(chunk)
            tokens = [tok for tok in re.split(r"\s+", chunk) if tok]
            if len(chunk) >= min_chars and len(tokens) >= min_tokens:
                spans.append({"text": chunk, "start": c_start, "end": c_end})
        pos = end

    if pos < len(text):
        chunk = text[pos:].strip()
        if chunk:
            c_start = text.find(chunk, pos)
            c_end = c_start + len(chunk)
            tokens = [tok for tok in re.split(r"\s+", chunk) if tok]
            if len(chunk) >= min_chars and len(tokens) >= min_tokens:
                spans.append({"text": chunk, "start": c_start, "end": c_end})

    return spans


def score_sentences(
    text: str,
    *,
    scorer: ScamScorer,
    warning_corpus: list[dict],
    warning_vecs: np.ndarray,
    centering_stats: dict,
    alpha: float,
    tau_s: float = 0.08,
    min_tokens: int = 4,
    min_chars: int = 25,
    embed_fn: Callable[..., np.ndarray] = embed,
) -> list[dict]:
    """Batch-embed sentence fragments in one call and score each against scam exemplars & warnings."""
    spans = split_sentences(text, min_tokens=min_tokens, min_chars=min_chars)
    if not spans:
        return []

    sent_texts = [s["text"] for s in spans]
    raw_vecs = embed_fn(sent_texts, purpose="sentences")
    groups = [script_of(t) for t in sent_texts]
    centered = apply_centering(raw_vecs, groups, centering_stats, alpha)

    results: list[dict] = []
    for sp, vec in zip(spans, centered):
        sc = scorer.score_vector(vec, top_types=1)
        advisory_id = None
        if len(warning_corpus) > 0 and len(warning_vecs) > 0:
            sims = warning_vecs @ vec
            best_pos = int(np.argmax(sims))
            advisory_id = warning_corpus[best_pos]["id"]
        results.append({
            "text": sp["text"],
            "start": sp["start"],
            "end": sp["end"],
            "score": round(float(sc["risk"]), 4),
            "type": sc["best_type"] if sc["risk"] >= tau_s else None,
            "advisory_id": advisory_id if sc["risk"] >= tau_s else None,
        })
    return results
