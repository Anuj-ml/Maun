"""Mutual-kNN / HDBSCAN clustering over centered warning + scam_exemplar vectors."""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Sequence

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components


def mutual_knn_clusters(
    vectors: np.ndarray,
    *,
    k: int = 8,
    tau_c: float = 0.68,
    min_size: int = 3,
) -> np.ndarray:
    """Cluster L2-normalized vectors via mutual kNN graph (cosine >= tau_c) + connected components."""
    n = len(vectors)
    if n == 0:
        return np.array([], dtype=int)
    if n == 1:
        return np.array([-1], dtype=int)

    vecs = vectors.astype(np.float32)
    sim = vecs @ vecs.T
    np.fill_diagonal(sim, -1.0)

    kk = min(k, n - 1)
    top_idx = np.argpartition(-sim, kk, axis=1)[:, :kk]
    knn_mask = np.zeros((n, n), dtype=bool)
    rows = np.arange(n)[:, None]
    knn_mask[rows, top_idx] = sim[rows, top_idx] >= tau_c

    adj = knn_mask & knn_mask.T
    n_comp, labels = connected_components(csr_matrix(adj), directed=False)

    counts = Counter(labels.tolist())
    remap: dict[int, int] = {}
    next_id = 0
    for cid in range(n_comp):
        if counts[cid] >= min_size:
            remap[cid] = next_id
            next_id += 1
        else:
            remap[cid] = -1

    return np.array([remap[int(c)] for c in labels], dtype=int)


def hdbscan_clusters(
    vectors: np.ndarray,
    *,
    min_cluster_size: int = 4,
) -> np.ndarray:
    """Cluster L2-normalized vectors using HDBSCAN on Euclidean distance (= sqrt(2 - 2*cos))."""
    import hdbscan
    from sklearn.metrics import pairwise_distances

    if len(vectors) < min_cluster_size:
        return np.full(len(vectors), -1, dtype=int)
    dist = pairwise_distances(vectors.astype(np.float32), metric="euclidean").astype(np.float64)
    np.fill_diagonal(dist, 0.0)
    clusterer = hdbscan.HDBSCAN(min_cluster_size=min_cluster_size, metric="precomputed")
    return clusterer.fit_predict(dist)


def build_clusters(
    corpus: Sequence[dict],
    centered_vectors: np.ndarray,
    *,
    method: str = "mutual_knn",
    knn_k: int = 8,
    tau_c: float = 0.68,
    tau_r: float = 0.62,
    min_size: int = 3,
    top_r_k: int = 3,
) -> tuple[list[dict], dict[str, str]]:
    """Build clusters from warning + scam_exemplar, then assign report items."""
    pool_idx = [i for i, it in enumerate(corpus) if it["type"] in ("warning", "scam_exemplar")]
    if not pool_idx:
        return [], {}

    pool_vecs = centered_vectors[[corpus[i]["vec_idx"] for i in pool_idx]].astype(np.float32)
    if method == "hdbscan":
        raw_labels = hdbscan_clusters(pool_vecs, min_cluster_size=max(3, min_size))
    else:
        raw_labels = mutual_knn_clusters(pool_vecs, k=knn_k, tau_c=tau_c, min_size=min_size)

    grouped: dict[int, list[int]] = defaultdict(list)
    for pos, lbl in enumerate(raw_labels):
        if int(lbl) >= 0:
            grouped[int(lbl)].append(pool_idx[pos])

    # Build deterministic cluster objects + assign reports
    report_idx = [i for i, it in enumerate(corpus) if it["type"] == "report"]
    report_vecs = (
        centered_vectors[[corpus[i]["vec_idx"] for i in report_idx]].astype(np.float32)
        if report_idx
        else np.zeros((0, centered_vectors.shape[1]), dtype=np.float32)
    )

    # Precompute cluster member matrices for report assignment
    cluster_mats: list[tuple[int, list[int], np.ndarray]] = []
    for cid in sorted(grouped.keys()):
        m_idxs = grouped[cid]
        mat = centered_vectors[[corpus[i]["vec_idx"] for i in m_idxs]].astype(np.float32)
        cluster_mats.append((cid, m_idxs, mat))

    assigned_reports: dict[int, list[int]] = defaultdict(list)
    item_to_cluster: dict[str, str] = {}

    if report_idx and cluster_mats:
        for r_pos, r_cidx in enumerate(report_idx):
            rv = report_vecs[r_pos]
            best_cid = -1
            best_score = -1.0
            for cid, _m_idxs, mat in cluster_mats:
                sims = mat @ rv
                kk = min(top_r_k, len(sims))
                top_sims = np.partition(sims, -kk)[-kk:]
                score = float(np.mean(top_sims))
                if score > best_score:
                    best_score = score
                    best_cid = cid
            if best_cid >= 0 and best_score >= tau_r:
                assigned_reports[best_cid].append(r_cidx)

    clusters_out: list[dict] = []
    for seq_idx, (cid, m_idxs, mat) in enumerate(cluster_mats):
        # Majority source-derived scam_type (tie-break: non-'other' first, then alphabetical)
        st_counts = Counter(corpus[i].get("scam_type") or "other" for i in m_idxs)
        non_other = [(cnt, st) for st, cnt in st_counts.items() if st != "other"]
        if non_other:
            non_other.sort(key=lambda x: (-x[0], x[1]))
            scam_type = non_other[0][1]
        else:
            scam_type = "other"

        # Medoid = member with highest sum of cosines inside cluster
        sim_mat = mat @ mat.T
        medoid_pos = int(np.argmax(np.sum(sim_mat, axis=1)))
        medoid_id = corpus[m_idxs[medoid_pos]]["id"]

        all_idxs = list(m_idxs) + assigned_reports.get(cid, [])
        all_idxs.sort(key=lambda i: corpus[i]["id"])
        cluster_id = f"cluster_{seq_idx:03d}_{scam_type}"

        by_lang: dict[str, dict[str, int]] = defaultdict(lambda: {"warnings": 0, "reports": 0, "exemplars": 0})
        member_ids: list[str] = []
        for idx in all_idxs:
            it = corpus[idx]
            member_ids.append(it["id"])
            item_to_cluster[it["id"]] = cluster_id
            lg = it["lang"]
            if it["type"] == "warning":
                by_lang[lg]["warnings"] += 1
            elif it["type"] == "report":
                by_lang[lg]["reports"] += 1
            elif it["type"] == "scam_exemplar":
                by_lang[lg]["exemplars"] += 1

        clusters_out.append({
            "cluster_id": cluster_id,
            "scam_type": scam_type,
            "medoid_id": medoid_id,
            "member_ids": member_ids,
            "by_lang": {lg: dict(counts) for lg, counts in sorted(by_lang.items())},
        })

    return clusters_out, item_to_cluster
