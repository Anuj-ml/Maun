"""Claim -> warning retrieval with pair collapsing, script preference, and calibrated abstention."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
import yaml

from pipeline.maun.center import center_query, load_centering_stats
from pipeline.maun.embed import embed
from pipeline.maun.script import script_of

ROOT = Path(__file__).resolve().parents[2]


def _pick_preferred_item(
    candidates: Sequence[dict],
    sims: Sequence[float],
    user_script: str,
) -> tuple[dict, float]:
    """Pick advisory in user's script first if near-tied, else highest-scoring hi/en, else top score."""
    best_idx = max(range(len(candidates)), key=lambda i: sims[i])
    best_sim = sims[best_idx]

    same_script = [i for i, c in enumerate(candidates) if c["script"] == user_script]
    if same_script:
        s_best = max(same_script, key=lambda i: sims[i])
        return candidates[s_best], best_sim

    readable = [i for i, c in enumerate(candidates) if c["lang"] in ("hi", "en")]
    if readable:
        r_best = max(readable, key=lambda i: sims[i])
        return candidates[r_best], best_sim

    return candidates[best_idx], best_sim


class WarningMatcher:
    def __init__(
        self,
        corpus: Sequence[dict],
        centered_vectors: np.ndarray,
        centering_stats: dict,
        *,
        alpha: float,
        tau_hi: float,
        tau_lo: float,
        top_k: int = 5,
        evidence_k: int = 3,
    ) -> None:
        self.corpus = list(corpus)
        self.vecs = centered_vectors.astype(np.float32)
        self.stats = centering_stats
        self.alpha = float(alpha)
        self.tau_hi = float(tau_hi)
        self.tau_lo = float(tau_lo)
        self.top_k = top_k
        self.evidence_k = evidence_k

        self.warning_indices = [i for i, item in enumerate(self.corpus) if item["type"] == "warning"]
        self.warning_vecs = (
            self.vecs[[self.corpus[i]["vec_idx"] for i in self.warning_indices]]
            if self.warning_indices
            else np.zeros((0, self.vecs.shape[1]), dtype=np.float32)
        )
        self.evidence_indices = [
            i for i, item in enumerate(self.corpus) if item["type"] in ("warning", "scam_exemplar")
        ]
        self.evidence_vecs = (
            self.vecs[[self.corpus[i]["vec_idx"] for i in self.evidence_indices]]
            if self.evidence_indices
            else np.zeros((0, self.vecs.shape[1]), dtype=np.float32)
        )

    def match_vector(self, query_vec_centered: np.ndarray, query_script: str) -> dict:
        if len(self.warning_indices) == 0:
            return {"status": "abstain", "matches": [], "pair_versions": [], "neighbors": []}

        sims = self.warning_vecs @ query_vec_centered.astype(np.float32)
        groups: dict[str, list[tuple[dict, float]]] = {}
        for pos, corpus_idx in enumerate(self.warning_indices):
            item = self.corpus[corpus_idx]
            key = item.get("pair_id") or item["id"]
            groups.setdefault(key, []).append((item, float(sims[pos])))

        collapsed: list[tuple[str, float, list[str]]] = []
        for _gkey, members in groups.items():
            cands = [m[0] for m in members]
            c_sims = [m[1] for m in members]
            chosen, max_sim = _pick_preferred_item(cands, c_sims, query_script)
            collapsed.append((chosen["id"], max_sim, [c["id"] for c in cands]))

        collapsed.sort(key=lambda x: x[1], reverse=True)
        top_matches = collapsed[: self.top_k]

        top1_sim = top_matches[0][1] if top_matches else 0.0
        if top1_sim >= self.tau_hi:
            status = "match"
        elif top1_sim >= self.tau_lo:
            status = "weak"
        else:
            status = "abstain"

        pair_versions = top_matches[0][2] if top_matches else []

        # Evidence receipts: top-k neighbors from OTHER scripts
        neighbors: list[dict] = []
        if len(self.evidence_indices) > 0:
            ev_sims = self.evidence_vecs @ query_vec_centered.astype(np.float32)
            order = np.argsort(-ev_sims)
            for pos in order:
                item = self.corpus[self.evidence_indices[int(pos)]]
                if item["script"] != query_script:
                    neighbors.append({"id": item["id"], "sim": round(float(ev_sims[int(pos)]), 4)})
                if len(neighbors) >= self.evidence_k:
                    break

        return {
            "status": status,
            "matches": [{"id": mid, "sim": round(sim, 4)} for mid, sim, _ in top_matches],
            "pair_versions": pair_versions,
            "neighbors": neighbors,
        }

    def match_text(
        self,
        text: str,
        *,
        embed_fn: Callable[..., np.ndarray] = embed,
    ) -> dict:
        raw_v = embed_fn([text], purpose="query")[0]
        q_centered = center_query(raw_v, text, self.stats, self.alpha)
        return self.match_vector(q_centered, script_of(text))


def main(argv: Sequence[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if not args:
        print("Usage: python -m pipeline.maun.match \"<text>\"", file=sys.stderr)
        return 1
    query_text = " ".join(args)
    corpus = json.loads((ROOT / "web" / "public" / "data" / "corpus.json").read_text(encoding="utf-8"))
    vecs = np.load(ROOT / "data" / "vectors" / "centered_default.npy")
    stats = load_centering_stats(ROOT / "data" / "vectors" / "centering.json")
    tuned = yaml.safe_load((ROOT / "configs" / "tuned.yaml").read_text(encoding="utf-8"))
    matcher = WarningMatcher(
        corpus,
        vecs,
        stats,
        alpha=float(tuned["alpha"]),
        tau_hi=float(tuned["tau_hi"]),
        tau_lo=float(tuned["tau_lo"]),
    )
    res = matcher.match_text(query_text)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
