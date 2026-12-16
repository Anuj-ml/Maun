"""Procrustes-aligned UMAP 2D layouts for raw vs centered embeddings."""
from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy.linalg import orthogonal_procrustes


def _normalize_xy(coords: np.ndarray) -> np.ndarray:
    if len(coords) == 0:
        return coords.astype(np.float32)
    centered = coords - np.mean(coords, axis=0, keepdims=True)
    max_abs = float(np.max(np.abs(centered)))
    if max_abs > 0:
        centered = centered / max_abs
    return np.clip(centered, -1.0, 1.0).astype(np.float32)


def compute_layouts(
    corpus: Sequence[dict],
    raw_vectors: np.ndarray,
    centered_vectors: np.ndarray,
    *,
    n_neighbors: int = 15,
    min_dist: float = 0.1,
    seed: int = 42,
) -> tuple[dict, dict]:
    """Compute UMAP on raw & centered vectors and align centered -> raw via orthogonal Procrustes."""
    import umap

    ids = [item["id"] for item in corpus]
    n = len(ids)
    if n < 4:
        zeros = [[0.0, 0.0] for _ in ids]
        return {"ids": ids, "xy": zeros}, {"ids": ids, "xy": zeros}

    eff_neighbors = min(n_neighbors, max(2, n - 1))
    reducer_raw = umap.UMAP(
        n_neighbors=eff_neighbors,
        min_dist=min_dist,
        metric="cosine",
        random_state=seed,
    )
    xy_raw = reducer_raw.fit_transform(raw_vectors.astype(np.float32))

    reducer_cen = umap.UMAP(
        n_neighbors=eff_neighbors,
        min_dist=min_dist,
        metric="cosine",
        random_state=seed,
    )
    xy_cen = reducer_cen.fit_transform(centered_vectors.astype(np.float32))

    # Align centered layout to raw layout via orthogonal Procrustes around zero-mean
    raw_zero = xy_raw - np.mean(xy_raw, axis=0, keepdims=True)
    cen_zero = xy_cen - np.mean(xy_cen, axis=0, keepdims=True)
    raw_scale = float(np.linalg.norm(raw_zero)) or 1.0
    cen_scale = float(np.linalg.norm(cen_zero)) or 1.0
    rot, _ = orthogonal_procrustes(cen_zero / cen_scale, raw_zero / raw_scale)
    xy_cen_aligned = (cen_zero / cen_scale) @ rot * raw_scale

    raw_norm = _normalize_xy(raw_zero)
    cen_norm = _normalize_xy(xy_cen_aligned)

    return (
        {"ids": ids, "xy": [[round(float(x), 4), round(float(y), 4)] for x, y in raw_norm]},
        {"ids": ids, "xy": [[round(float(x), 4), round(float(y), 4)] for x, y in cen_norm]},
    )
