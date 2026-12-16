"""Script-level mean centering (language-cone debiasing) for Param 2 vectors."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

import numpy as np

from pipeline.maun.script import script_of


def l2_normalize(arr: np.ndarray) -> np.ndarray:
    if arr.ndim == 1:
        n = float(np.linalg.norm(arr))
        return (arr / n).astype(np.float32) if n > 0 else arr.astype(np.float32)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return (arr / norms).astype(np.float32)


def fit_centering_stats(
    vectors: np.ndarray,
    groups: Sequence[str],
    *,
    shrinkage_k: int = 20,
) -> dict:
    """Compute shrunk per-group centroids over corpus vectors (never queries)."""
    if len(vectors) != len(groups):
        raise ValueError("vectors and groups length mismatch")
    if len(vectors) == 0:
        raise ValueError("cannot fit centering stats on empty corpus")

    vecs = vectors.astype(np.float32)
    mu_global = np.mean(vecs, axis=0)

    by_group: dict[str, list[int]] = {}
    for idx, grp in enumerate(groups):
        by_group.setdefault(grp, []).append(idx)

    group_means: dict[str, list[float]] = {}
    group_counts: dict[str, int] = {}
    for grp, indices in sorted(by_group.items()):
        n = len(indices)
        mu_g = np.mean(vecs[indices], axis=0)
        shrunk = (n * mu_g + shrinkage_k * mu_global) / (n + shrinkage_k)
        group_means[grp] = shrunk.astype(np.float32).tolist()
        group_counts[grp] = n

    return {
        "shrinkage_k": int(shrinkage_k),
        "dims": int(vecs.shape[1]),
        "mu_global": mu_global.astype(np.float32).tolist(),
        "group_means": group_means,
        "group_counts": group_counts,
    }


def apply_centering(
    vectors: np.ndarray,
    groups: Sequence[str],
    stats: dict,
    alpha: float,
) -> np.ndarray:
    """Center vectors via normalize(v - alpha * mu_g')."""
    vecs = vectors.astype(np.float32)
    if alpha == 0.0:
        return l2_normalize(vecs)

    mu_global = np.asarray(stats["mu_global"], dtype=np.float32)
    group_means = {
        g: np.asarray(m, dtype=np.float32) for g, m in stats["group_means"].items()
    }
    offsets = np.stack([group_means.get(g, mu_global) for g in groups], axis=0)
    return l2_normalize(vecs - float(alpha) * offsets)


def center_query(vec: np.ndarray, text: str, stats: dict, alpha: float) -> np.ndarray:
    """Center a single query vector using script_of(text) (no language-ID allowed)."""
    grp = script_of(text)
    out = apply_centering(vec.reshape(1, -1), [grp], stats, alpha)
    return out[0]


def save_centering_stats(path: Path, stats: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(stats, sort_keys=True), encoding="utf-8")


def load_centering_stats(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
