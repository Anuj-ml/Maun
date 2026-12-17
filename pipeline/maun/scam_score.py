"""Non-parametric exemplar-based scam-intent scoring (no trained classifiers)."""
from __future__ import annotations

from collections import defaultdict
from typing import Sequence

import numpy as np


def _mean_topk(sims: np.ndarray, k: int) -> float:
    if sims.size == 0:
        return 0.0
    kk = min(k, sims.size)
    if kk == sims.size:
        return float(np.mean(sims))
    top_idx = np.argpartition(sims, -kk)[-kk:]
    return float(np.mean(sims[top_idx]))


class ScamScorer:
    """Compute per-scam-type excess similarity over genuine official exemplars."""

    def __init__(
        self,
        scam_vecs_by_type: dict[str, np.ndarray],
        legit_vecs: np.ndarray,
        top_k: int = 3,
    ) -> None:
        self.scam_vecs_by_type = {
            k: v.astype(np.float32) for k, v in scam_vecs_by_type.items() if len(v) > 0
        }
        self.legit_vecs = legit_vecs.astype(np.float32)
        self.top_k = top_k

    @classmethod
    def from_corpus(
        cls,
        corpus: Sequence[dict],
        vectors: np.ndarray,
        top_k: int = 3,
    ) -> "ScamScorer":
        scam_idx_by_type: dict[str, list[int]] = defaultdict(list)
        legit_idx: list[int] = []
        for item in corpus:
            t = item["type"]
            if t == "scam_exemplar":
                st = item.get("scam_type") or "other"
                if st != "other":
                    scam_idx_by_type[st].append(item["vec_idx"])
            elif t == "legit_exemplar":
                legit_idx.append(item["vec_idx"])
        # Augment any scam_type with < 5 scam_exemplars using warnings of that scam_type
        for item in corpus:
            if item["type"] == "warning":
                st = item.get("scam_type") or "other"
                if st != "other" and len(scam_idx_by_type[st]) < 5:
                    scam_idx_by_type[st].append(item["vec_idx"])

        scam_vecs = {st: vectors[idxs] for st, idxs in scam_idx_by_type.items() if idxs}
        legit_vecs = vectors[legit_idx] if legit_idx else np.zeros((0, vectors.shape[1]), dtype=np.float32)
        return cls(scam_vecs, legit_vecs, top_k=top_k)

    def score_vector(self, vec: np.ndarray, top_types: int = 3) -> dict:
        """Score a single L2-normalized vector against scam vs legit exemplars."""
        v = vec.astype(np.float32)
        legit_sims = self.legit_vecs @ v if len(self.legit_vecs) > 0 else np.array([], dtype=np.float32)
        legit_base = _mean_topk(legit_sims, self.top_k)

        scores: dict[str, float] = {}
        for st, mat in self.scam_vecs_by_type.items():
            sims = mat @ v
            scores[st] = round(_mean_topk(sims, self.top_k) - legit_base, 6)

        ordered = dict(sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_types])
        best_type, risk = next(iter(ordered.items()), ("other", 0.0))
        return {
            "risk": float(risk),
            "best_type": best_type,
            "scam_scores": ordered,
            "all_scores": scores,
        }
