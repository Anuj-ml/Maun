"""Cross-lingual lineage graphs and emerging-variant flagging per cluster."""
from __future__ import annotations

from typing import Sequence

import numpy as np


def build_lineage(
    clusters: Sequence[dict],
    corpus: Sequence[dict],
    centered_vectors: np.ndarray,
    *,
    tau_lo: float = 0.56,
) -> list[dict]:
    """For each cluster, connect dated items to their most similar earlier item in a different language."""
    by_id = {item["id"]: item for item in corpus}
    warning_indices = [item["vec_idx"] for item in corpus if item["type"] == "warning"]
    warning_vecs = (
        centered_vectors[warning_indices].astype(np.float32)
        if warning_indices
        else np.zeros((0, centered_vectors.shape[1]), dtype=np.float32)
    )

    out: list[dict] = []
    for cl in clusters:
        dated_items = [
            by_id[mid]
            for mid in cl["member_ids"]
            if mid in by_id and by_id[mid].get("date")
        ]
        dated_items.sort(key=lambda it: (it["date"], it["id"]))

        nodes = [
            {"id": it["id"], "date": it["date"], "lang": it["lang"]}
            for it in dated_items
        ]
        edges: list[dict] = []
        for idx, curr in enumerate(dated_items):
            if idx == 0:
                continue
            curr_vec = centered_vectors[curr["vec_idx"]].astype(np.float32)
            earlier_diff = [
                prev for prev in dated_items[:idx]
                if prev["date"] <= curr["date"] and prev["lang"] != curr["lang"]
            ]
            if not earlier_diff:
                continue
            prev_vecs = centered_vectors[[p["vec_idx"] for p in earlier_diff]].astype(np.float32)
            sims = prev_vecs @ curr_vec
            best_pos = int(np.argmax(sims))
            edges.append({
                "from": earlier_diff[best_pos]["id"],
                "to": curr["id"],
                "sim_delta": round(float(sims[best_pos]), 4),
            })

        emerging: list[str] = []
        if len(warning_vecs) > 0:
            for it in dated_items:
                if it["type"] == "warning":
                    continue
                v = centered_vectors[it["vec_idx"]].astype(np.float32)
                best_warn = float(np.max(warning_vecs @ v))
                if best_warn < tau_lo:
                    emerging.append(it["id"])

        out.append({
            "cluster_id": cl["cluster_id"],
            "nodes": nodes,
            "edges": edges,
            "emerging": emerging,
        })

    return out
