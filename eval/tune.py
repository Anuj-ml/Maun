#!/usr/bin/env python3
"""Tune Maun thresholds and centering alpha strictly on the DEV split."""
from __future__ import annotations

import hashlib
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import yaml
from sklearn.metrics import adjusted_rand_score

from pipeline.maun.center import apply_centering, fit_centering_stats
from pipeline.maun.cluster import hdbscan_clusters, mutual_knn_clusters
from pipeline.maun.scam_score import ScamScorer

CORPUS_PATH = ROOT / "data" / "processed" / "corpus.json"
RAW_VECS_PATH = ROOT / "data" / "vectors" / "raw_default.npy"
TUNED_PATH = ROOT / "configs" / "tuned.yaml"
ENGINE_PATH = ROOT / "configs" / "engine.yaml"


def _dev_hash(dev_items: list[dict]) -> str:
    payload = "|".join(sorted(it["id"] for it in dev_items))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _build_pair_lookup(corpus: list[dict], warning_idx: list[int]) -> tuple[dict[str, set[str]], dict[str, list[int]], dict[int, int]]:
    pair_warn_langs: dict[str, set[str]] = defaultdict(set)
    pair_warn_pos: dict[str, list[int]] = defaultdict(list)
    wi_to_pos: dict[int, int] = {}
    for pos, wi in enumerate(warning_idx):
        wi_to_pos[wi] = pos
        pid = corpus[wi].get("pair_id")
        if pid:
            pair_warn_langs[pid].add(corpus[wi]["lang"])
            pair_warn_pos[pid].append(pos)
    return pair_warn_langs, pair_warn_pos, wi_to_pos


def _recall_at_k_fast(
    queries_idx: list[int],
    warning_idx: list[int],
    pair_warn_pos: dict[str, list[int]],
    wi_to_pos: dict[int, int],
    corpus: list[dict],
    vecs: np.ndarray,
    k: int = 5,
) -> float:
    if not queries_idx or not warning_idx:
        return 0.0
    sim_mat = vecs[queries_idx] @ vecs[warning_idx].T
    hits = 0
    total = 0
    for q_row, qi in enumerate(queries_idx):
        q = corpus[qi]
        pid = q.get("pair_id")
        if not pid:
            continue
        targets = {
            pos for pos in pair_warn_pos.get(pid, ())
            if corpus[warning_idx[pos]]["lang"] != q["lang"]
        }
        if not targets:
            continue
        sims = sim_mat[q_row]
        self_pos = wi_to_pos.get(qi)
        if self_pos is not None:
            sims[self_pos] = -2.0
        top_pos = np.argpartition(-sims, min(k, len(sims) - 1))[:k]
        if any(int(p) in targets for p in top_pos):
            hits += 1
        total += 1
    return hits / total if total else 0.0


def main() -> int:
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    raw_vecs = np.load(RAW_VECS_PATH).astype(np.float32)
    engine_cfg = yaml.safe_load(ENGINE_PATH.read_text(encoding="utf-8"))
    stats = fit_centering_stats(
        raw_vecs,
        [it["script"] for it in corpus],
        shrinkage_k=int(engine_cfg.get("center_shrinkage_k", 20)),
    )

    dev_idx = [i for i, it in enumerate(corpus) if it["split"] == "dev"]
    dev_items = [corpus[i] for i in dev_idx]
    dev_warn_idx = [i for i in dev_idx if corpus[i]["type"] == "warning"]
    pair_warn_langs, pair_warn_pos, wi_to_pos = _build_pair_lookup(corpus, dev_warn_idx)

    dev_queries = [
        i for i in dev_idx
        if corpus[i]["type"] in ("warning", "scam_exemplar")
        and corpus[i].get("pair_id")
        and any(lg != corpus[i]["lang"] for lg in pair_warn_langs.get(corpus[i]["pair_id"], ()))
    ]

    # 1. Sweep alpha on dev by E1 Recall@5
    best_alpha = 0.5
    best_r5 = -1.0
    for alpha in [0.0, 0.25, 0.5, 0.75, 1.0]:
        cen = apply_centering(raw_vecs, [it["script"] for it in corpus], stats, alpha)
        r5 = _recall_at_k_fast(dev_queries, dev_warn_idx, pair_warn_pos, wi_to_pos, corpus, cen, k=5)
        print(f"dev alpha={alpha}: Recall@5={r5:.4f}", flush=True)
        if r5 > best_r5:
            best_r5 = r5
            best_alpha = alpha

    cen_vecs = apply_centering(raw_vecs, [it["script"] for it in corpus], stats, best_alpha)

    # 2. Tune tau_hi / tau_lo on dev (F0.5 of answered & correct)
    w_vecs = cen_vecs[dev_warn_idx] if dev_warn_idx else np.zeros((0, cen_vecs.shape[1]), dtype=np.float32)
    in_scope_sims: list[tuple[float, bool]] = []
    if len(w_vecs) > 0 and dev_queries:
        q_sim = cen_vecs[dev_queries] @ w_vecs.T
        for row, qi in enumerate(dev_queries):
            self_pos = wi_to_pos.get(qi)
            if self_pos is not None:
                q_sim[row, self_pos] = -2.0
            best_pos = int(np.argmax(q_sim[row]))
            best_sim = float(q_sim[row, best_pos])
            correct = corpus[dev_warn_idx[best_pos]].get("pair_id") == corpus[qi].get("pair_id")
            in_scope_sims.append((best_sim, bool(correct)))

    oos_idx = [
        i for i in dev_idx
        if corpus[i]["type"] in ("legit_exemplar", "report") and corpus[i]["scam_type"] == "other"
    ][:250]
    oos_sims: list[float] = []
    if len(w_vecs) > 0 and oos_idx:
        oos_sims = np.max(cen_vecs[oos_idx] @ w_vecs.T, axis=1).tolist()

    best_tau_hi = 0.72
    best_f05 = -1.0
    beta2 = 0.25
    all_cands = [s for s, _ in in_scope_sims] + oos_sims
    if all_cands:
        grid = np.linspace(max(0.35, min(all_cands)), min(0.95, max(all_cands)), 25)
        for tau in grid:
            tp = sum(1 for s, ok in in_scope_sims if s >= tau and ok)
            fp = sum(1 for s, ok in in_scope_sims if s >= tau and not ok) + sum(1 for s in oos_sims if s >= tau)
            fn = sum(1 for s, _ in in_scope_sims if s < tau)
            prec = tp / (tp + fp) if (tp + fp) else 0.0
            rec = tp / (tp + fn) if (tp + fn) else 0.0
            denom = beta2 * prec + rec
            f05 = (1 + beta2) * prec * rec / denom if denom > 0 else 0.0
            if f05 > best_f05:
                best_f05 = f05
                best_tau_hi = float(tau)
    best_tau_lo = round(max(0.30, best_tau_hi - 0.14), 4)

    # 3. Tune tau_scam on dev scam items (scam_type != other) vs legit_exemplar
    dev_corpus = [corpus[i] for i in dev_idx]
    scorer = ScamScorer.from_corpus(dev_corpus, cen_vecs)
    pos_scores = [
        scorer.score_vector(cen_vecs[i])["risk"]
        for i in dev_idx
        if corpus[i]["type"] in ("scam_exemplar", "warning") and corpus[i]["scam_type"] != "other"
    ]
    neg_scores = [scorer.score_vector(cen_vecs[i])["risk"] for i in dev_idx if corpus[i]["type"] == "legit_exemplar"]
    best_tau_scam = 0.06
    if pos_scores and neg_scores:
        best_acc = -1.0
        for t in np.linspace(min(neg_scores), max(pos_scores), 30):
            acc = (
                sum(1 for s in pos_scores if s >= t) + sum(1 for s in neg_scores if s < t)
            ) / (len(pos_scores) + len(neg_scores))
            if acc > best_acc:
                best_acc = acc
                best_tau_scam = float(t)

    # 4. Tune clustering tau_c and method on dev items with known non-other scam_type
    cl_idx = [
        i for i in dev_idx
        if corpus[i]["type"] in ("warning", "scam_exemplar") and corpus[i]["scam_type"] != "other"
    ]
    best_tau_c = 0.68
    best_method = "mutual_knn"
    if len(cl_idx) >= 10:
        true_labels = [corpus[i]["scam_type"] for i in cl_idx]
        cl_vecs = cen_vecs[cl_idx]
        best_ari = -1.0
        for tc in [0.58, 0.63, 0.68, 0.73, 0.78]:
            pred = mutual_knn_clusters(cl_vecs, k=int(engine_cfg.get("cluster_knn_k", 8)), tau_c=tc, min_size=3)
            ari = float(adjusted_rand_score(true_labels, pred))
            if ari > best_ari:
                best_ari = ari
                best_tau_c = tc
                best_method = "mutual_knn"
        h_pred = hdbscan_clusters(cl_vecs, min_cluster_size=4)
        h_ari = float(adjusted_rand_score(true_labels, h_pred))
        if h_ari > best_ari:
            best_method = "hdbscan"

    tuned = {
        "alpha": float(best_alpha),
        "tau_hi": round(float(best_tau_hi), 4),
        "tau_lo": round(float(best_tau_lo), 4),
        "tau_scam": round(float(best_tau_scam), 4),
        "tau_s": round(float(best_tau_scam), 4),
        "tau_c": round(float(best_tau_c), 4),
        "tau_r": round(max(0.45, float(best_tau_c) - 0.06), 4),
        "cluster_method": best_method,
        "tuned_at": datetime.now(timezone.utc).isoformat(),
        "dev_split_hash": _dev_hash(dev_items),
        "dev_recall_at_5": round(float(best_r5), 4),
    }
    TUNED_PATH.write_text(yaml.safe_dump(tuned, sort_keys=False), encoding="utf-8")
    print("Tuned on dev:", json.dumps(tuned, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
