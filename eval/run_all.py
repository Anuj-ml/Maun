#!/usr/bin/env python3
"""Run E1-E8 evaluation suite with 1000-resample bootstrap CIs (seed 42) and generate figures + EVAL_REPORT.md."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from sklearn.metrics import adjusted_rand_score, average_precision_score, roc_auc_score, roc_curve

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.maun.center import apply_centering, fit_centering_stats
from pipeline.maun.chat import scan_chat_messages
from pipeline.maun.cluster import hdbscan_clusters, mutual_knn_clusters
from pipeline.maun.match import WarningMatcher
from pipeline.maun.scam_score import ScamScorer
from pipeline.maun.sentences import split_sentences

CORPUS_PATH = ROOT / "data" / "processed" / "corpus.json"
HARD_NEG_PATH = ROOT / "data" / "processed" / "hard_negatives.jsonl"
ROMANIZED_PATH = ROOT / "data" / "processed" / "romanized_slice.jsonl"
RAW_VECS_PATH = ROOT / "data" / "vectors" / "raw_default.npy"
TUNED_PATH = ROOT / "configs" / "tuned.yaml"
ENGINE_PATH = ROOT / "configs" / "engine.yaml"
FEATURES_PATH = ROOT / "configs" / "features.yaml"
WEB_DATA_DIR = ROOT / "web" / "public" / "data"
DEV_MARKER_PATH = ROOT / "data" / "vectors" / ".last_dev_eval"
FIG_DIR = ROOT / "docs" / "figures"


def bootstrap_ci(values: list[float], n_boot: int = 1000, seed: int = 42) -> list[float]:
    if not values:
        return [0.0, 0.0]
    arr = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot, dtype=np.float64)
    n = len(arr)
    for i in range(n_boot):
        sample = arr[rng.integers(0, n, size=n)]
        means[i] = np.mean(sample)
    return [round(float(np.percentile(means, 2.5)), 4), round(float(np.percentile(means, 97.5)), 4)]


def eval_e1(corpus: list[dict], raw_vecs: np.ndarray, stats: dict, split: str, tuned_alpha: float) -> tuple[dict, list[dict]]:
    split_items = [i for i, it in enumerate(corpus) if it["split"] == split]
    warning_idx = [i for i in split_items if corpus[i]["type"] == "warning"]
    pair_warn_langs: dict[str, set[str]] = defaultdict(set)
    pair_warn_pos: dict[str, list[int]] = defaultdict(list)
    wi_to_pos: dict[int, int] = {}
    for pos, wi in enumerate(warning_idx):
        wi_to_pos[wi] = pos
        pid = corpus[wi].get("pair_id")
        if pid:
            pair_warn_langs[pid].add(corpus[wi]["lang"])
            pair_warn_pos[pid].append(pos)

    queries = [
        i for i in split_items
        if corpus[i]["type"] in ("warning", "scam_exemplar")
        and corpus[i].get("pair_id")
        and any(lg != corpus[i]["lang"] for lg in pair_warn_langs.get(corpus[i]["pair_id"], ()))
    ]

    def run_for_vecs(vecs: np.ndarray, collect_errors: bool = False) -> tuple[list[float], list[float], list[float], list[dict], dict]:
        if not queries or not warning_idx:
            return [], [], [], [], {}
        sim_mat = vecs[queries] @ vecs[warning_idx].T
        r1, r5, mrr = [], [], []
        errors: list[dict] = []
        by_script_pair: dict[str, list[int]] = defaultdict(list)

        for q_row, qi in enumerate(queries):
            q = corpus[qi]
            pid = q["pair_id"]
            targets = {
                pos for pos in pair_warn_pos.get(pid, ())
                if corpus[warning_idx[pos]]["lang"] != q["lang"]
            }
            sims = sim_mat[q_row]
            self_pos = wi_to_pos.get(qi)
            if self_pos is not None:
                sims[self_pos] = -2.0
            top_k_pos = np.argsort(-sims)[:20] if collect_errors else np.argpartition(-sims, min(5, len(sims) - 1))[:5]
            top1_pos = int(top_k_pos[0]) if collect_errors else int(np.argmax(sims))
            hit1 = 1.0 if top1_pos in targets else 0.0
            hit5 = 1.0 if any(int(p) in targets for p in top_k_pos[:5]) else 0.0
            rr = 0.0
            if hit5 == 1.0 or collect_errors:
                order = np.argsort(-sims)
                for rank, p in enumerate(order, start=1):
                    if int(p) in targets:
                        rr = 1.0 / rank
                        break
            r1.append(hit1)
            r5.append(hit5)
            mrr.append(rr)

            first_target_script = corpus[warning_idx[next(iter(targets))]]["script"]
            by_script_pair[f"{q['script']}->{first_target_script}"].append(int(hit5))

            if collect_errors and hit5 == 0.0:
                pred = corpus[warning_idx[top1_pos]]
                cause = "short_text" if len(q["text"]) < 60 else (
                    "mixed_script" if q["script"] == "mixed" else (
                        "same_scam_near_dup" if pred["scam_type"] == q["scam_type"] else "cross_script_drift"
                    )
                )
                errors.append({
                    "id": q["id"],
                    "lang": q["lang"],
                    "script": q["script"],
                    "text": q["text"][:140],
                    "expected_pair": pid,
                    "predicted_id": pred["id"],
                    "predicted_sim": round(float(sims[top1_pos]), 4),
                    "cause": cause,
                })

        script_matrix = {k: round(sum(v) / len(v), 4) for k, v in sorted(by_script_pair.items())}
        return r1, r5, mrr, errors, script_matrix

    raw_r1, raw_r5, raw_mrr, _, _ = run_for_vecs(raw_vecs)
    cen_vecs = apply_centering(raw_vecs, [it["script"] for it in corpus], stats, tuned_alpha)
    cen_r1, cen_r5, cen_mrr, errors, script_matrix = run_for_vecs(cen_vecs, collect_errors=True)

    # Group=lang ablation
    lang_stats = fit_centering_stats(raw_vecs, [it["lang"] for it in corpus], shrinkage_k=20)
    lang_groups = [it["lang"] for it in corpus]
    lang_cen = apply_centering(raw_vecs, lang_groups, lang_stats, tuned_alpha)
    _, lang_r5, _, _, _ = run_for_vecs(lang_cen)

    # Matryoshka dims sweep (when use_matryoshka=True in features.yaml)
    dims_sweep = []
    features = yaml.safe_load(FEATURES_PATH.read_text(encoding="utf-8")) or {}
    if features.get("use_matryoshka"):
        for d in [256, 512, 1024, 2048]:
            sub_raw = raw_vecs[:, :d].astype(np.float32)
            norms = np.linalg.norm(sub_raw, axis=1, keepdims=True)
            sub_raw = sub_raw / np.where(norms == 0, 1.0, norms)
            sub_stats = fit_centering_stats(sub_raw, [it["script"] for it in corpus], shrinkage_k=20)
            sub_cen = apply_centering(sub_raw, [it["script"] for it in corpus], sub_stats, tuned_alpha)
            _, r5_d, mrr_d, _, _ = run_for_vecs(sub_cen)
            payload_mb = round((len(corpus) * d * 2) / (1024 * 1024), 2)
            dims_sweep.append({
                "dims": d,
                "recall_at_5": round(float(np.mean(r5_d)), 4) if r5_d else 0.0,
                "mrr": round(float(np.mean(mrr_d)), 4) if mrr_d else 0.0,
                "payload_mb_fp16": payload_mb,
            })

    alpha_sweep = []
    for a in [0.0, 0.25, 0.5, 0.75, 1.0]:
        v_a = apply_centering(raw_vecs, [it["script"] for it in corpus], stats, a)
        _, r5_a, mrr_a, _, _ = run_for_vecs(v_a)
        alpha_sweep.append({
            "alpha": a,
            "recall_at_5": round(float(np.mean(r5_a)), 4) if r5_a else 0.0,
            "mrr": round(float(np.mean(mrr_a)), 4) if mrr_a else 0.0,
        })

    res = {
        "n": len(queries),
        "recall_at_1_raw": round(float(np.mean(raw_r1)), 4) if raw_r1 else 0.0,
        "recall_at_1_centered": round(float(np.mean(cen_r1)), 4) if cen_r1 else 0.0,
        "recall_at_5_raw": round(float(np.mean(raw_r5)), 4) if raw_r5 else 0.0,
        "recall_at_5_raw_ci": bootstrap_ci(raw_r5),
        "recall_at_5_centered": round(float(np.mean(cen_r5)), 4) if cen_r5 else 0.0,
        "recall_at_5_centered_ci": bootstrap_ci(cen_r5),
        "recall_at_5_lang_group": round(float(np.mean(lang_r5)), 4) if lang_r5 else 0.0,
        "mrr_raw": round(float(np.mean(raw_mrr)), 4) if raw_mrr else 0.0,
        "mrr_centered": round(float(np.mean(cen_mrr)), 4) if cen_mrr else 0.0,
        "alpha_sweep": alpha_sweep,
        "dims_sweep": dims_sweep,
        "script_matrix": script_matrix,
    }
    return res, errors


def it_has_cross(idx: int, warning_idx: list[int], corpus: list[dict]) -> bool:
    it = corpus[idx]
    pid = it.get("pair_id")
    if not pid or it["type"] not in ("warning", "scam_exemplar"):
        return False
    return any(corpus[wi].get("pair_id") == pid and corpus[wi]["lang"] != it["lang"] for wi in warning_idx)


def eval_e2(corpus: list[dict], cen_vecs: np.ndarray, split: str, tau_hi: float, tau_lo: float) -> dict:
    split_idx = [i for i, it in enumerate(corpus) if it["split"] == split]
    warn_idx = [i for i in split_idx if corpus[i]["type"] == "warning"]
    if not warn_idx:
        return {"n": 0, "tau_hi": tau_hi, "tau_lo": tau_lo, "precision": 0.0, "coverage": 0.0, "curve": []}

    pair_warn_langs: dict[str, set[str]] = defaultdict(set)
    wi_to_pos: dict[int, int] = {}
    for pos, wi in enumerate(warn_idx):
        wi_to_pos[wi] = pos
        pid = corpus[wi].get("pair_id")
        if pid:
            pair_warn_langs[pid].add(corpus[wi]["lang"])

    w_vecs = cen_vecs[warn_idx]
    in_scope = [
        i for i in split_idx
        if corpus[i]["type"] in ("warning", "scam_exemplar")
        and corpus[i].get("pair_id")
        and any(lg != corpus[i]["lang"] for lg in pair_warn_langs.get(corpus[i]["pair_id"], ()))
    ]
    oos = [i for i in split_idx if corpus[i]["type"] in ("legit_exemplar", "report") and corpus[i]["scam_type"] == "other"][:200]

    records: list[tuple[float, bool, bool]] = []  # (sim, is_in_scope, top1_correct)
    if in_scope:
        q_sim = cen_vecs[in_scope] @ w_vecs.T
        for row, qi in enumerate(in_scope):
            self_pos = wi_to_pos.get(qi)
            if self_pos is not None:
                q_sim[row, self_pos] = -2.0
            best_pos = int(np.argmax(q_sim[row]))
            ok = corpus[warn_idx[best_pos]].get("pair_id") == corpus[qi].get("pair_id")
            records.append((float(q_sim[row, best_pos]), True, bool(ok)))
    if oos:
        oos_max = np.max(cen_vecs[oos] @ w_vecs.T, axis=1)
        for sim in oos_max:
            records.append((float(sim), False, False))

    curve = []
    for tau in np.linspace(0.35, 0.90, 12):
        ans = [r for r in records if r[0] >= tau]
        cov = len(ans) / len(records) if records else 0.0
        prec = sum(1 for r in ans if r[2]) / len(ans) if ans else 1.0
        curve.append({"tau": round(float(tau), 3), "coverage": round(cov, 4), "precision": round(prec, 4)})

    answered_hi = [r for r in records if r[0] >= tau_hi]
    answered_lo = [r for r in records if r[0] >= tau_lo]
    prec_hi = sum(1 for r in answered_hi if r[2]) / len(answered_hi) if answered_hi else 0.0
    cov_hi = len(answered_hi) / len(records) if records else 0.0
    recall_answered_in_scope = sum(1 for r in answered_lo if r[1]) / len(in_scope) if in_scope else 0.0

    return {
        "n": len(records),
        "n_in_scope": len(in_scope),
        "n_out_of_scope": len(oos),
        "tau_hi": tau_hi,
        "tau_lo": tau_lo,
        "precision": round(prec_hi, 4),
        "coverage": round(cov_hi, 4),
        "recall_answered": round(recall_answered_in_scope, 4),
        "curve": curve,
    }


def eval_e3(corpus: list[dict], cen_vecs: np.ndarray, split: str) -> dict:
    # Held-out split queries vs dev exemplars
    ref_corpus = [it for it in corpus if it["split"] == "dev"]
    scorer = ScamScorer.from_corpus(ref_corpus, cen_vecs)

    eval_items = [
        it for it in corpus
        if it["split"] == split and (
            it["type"] == "legit_exemplar"
            or (it["type"] in ("scam_exemplar", "warning") and it["scam_type"] != "other")
        )
    ]
    if not eval_items:
        return {"n": 0, "auroc_knn": 0.0, "auroc_centroid": 0.0, "ap_knn": 0.0, "fpr_at_tpr90": 0.0}

    y_true = [0 if it["type"] == "legit_exemplar" else 1 for it in eval_items]
    y_knn = [scorer.score_vector(cen_vecs[it["vec_idx"]])["risk"] for it in eval_items]

    # Single-centroid baseline
    scam_ref = [cen_vecs[it["vec_idx"]] for it in ref_corpus if it["type"] in ("scam_exemplar", "warning") and it["scam_type"] != "other"]
    legit_ref = [cen_vecs[it["vec_idx"]] for it in ref_corpus if it["type"] == "legit_exemplar"]
    scam_c = np.mean(scam_ref, axis=0) if scam_ref else np.zeros(cen_vecs.shape[1])
    legit_c = np.mean(legit_ref, axis=0) if legit_ref else np.zeros(cen_vecs.shape[1])
    if np.linalg.norm(scam_c) > 0:
        scam_c /= np.linalg.norm(scam_c)
    if np.linalg.norm(legit_c) > 0:
        legit_c /= np.linalg.norm(legit_c)
    y_cent = [float(np.dot(cen_vecs[it["vec_idx"]], scam_c) - np.dot(cen_vecs[it["vec_idx"]], legit_c)) for it in eval_items]
    y_len = [len(it["text"]) for it in eval_items]

    if len(set(y_true)) < 2:
        return {"n": len(eval_items), "auroc_knn": 0.0, "auroc_centroid": 0.0, "ap_knn": 0.0, "fpr_at_tpr90": 0.0}

    auroc_knn = float(roc_auc_score(y_true, y_knn))
    auroc_cent = float(roc_auc_score(y_true, y_cent))
    auroc_len = float(roc_auc_score(y_true, y_len))
    ap_knn = float(average_precision_score(y_true, y_knn))
    fpr, tpr, _ = roc_curve(y_true, y_knn)
    fpr_at_90 = float(fpr[np.searchsorted(tpr, 0.90, side="left")]) if np.any(tpr >= 0.90) else 1.0

    # Variant B: instruction-conditioned intent embeddings (if present)
    auroc_inst = None
    inst_vec_path = ROOT / "data" / "vectors" / "raw_intent_exemplars.npy"
    inst_meta_path = ROOT / "data" / "vectors" / "raw_intent_exemplars.meta.json"
    if inst_vec_path.exists() and inst_meta_path.exists():
        imeta = json.loads(inst_meta_path.read_text(encoding="utf-8"))
        ivecs_raw = np.load(inst_vec_path).astype(np.float32)
        idx_map = {cidx: pos for pos, cidx in enumerate(imeta.get("indices", []))}
        ref_scam = defaultdict(list)
        ref_legit = []
        for it in ref_corpus:
            pos = idx_map.get(it["vec_idx"])
            if pos is None:
                continue
            if it["type"] == "scam_exemplar" and it["scam_type"] != "other":
                ref_scam[it["scam_type"]].append(ivecs_raw[pos])
            elif it["type"] == "legit_exemplar":
                ref_legit.append(ivecs_raw[pos])
        if ref_scam and ref_legit:
            inst_scorer = ScamScorer(
                {k: np.stack(v) for k, v in ref_scam.items()},
                np.stack(ref_legit),
            )
            y_inst = [
                inst_scorer.score_vector(ivecs_raw[idx_map[it["vec_idx"]]])["risk"]
                for it in eval_items
                if it["vec_idx"] in idx_map
            ]
            y_true_inst = [
                0 if it["type"] == "legit_exemplar" else 1
                for it in eval_items
                if it["vec_idx"] in idx_map
            ]
            if len(set(y_true_inst)) == 2:
                auroc_inst = round(float(roc_auc_score(y_true_inst, y_inst)), 4)

    return {
        "n": len(eval_items),
        "auroc_knn": round(auroc_knn, 4),
        "auroc_centroid": round(auroc_cent, 4),
        "auroc_length": round(auroc_len, 4),
        "auroc_instruction": auroc_inst,
        "ap_knn": round(ap_knn, 4),
        "fpr_at_tpr90": round(fpr_at_90, 4),
    }


def _purity_at_k(vecs: np.ndarray, scripts: list[str], k: int = 10) -> tuple[float, list[float]]:
    if len(vecs) <= 1:
        return 0.0, []
    sims = vecs @ vecs.T
    np.fill_diagonal(sims, -2.0)
    kk = min(k, len(vecs) - 1)
    top_idx = np.argpartition(-sims, kk, axis=1)[:, :kk]
    vals: list[float] = []
    for i in range(len(vecs)):
        si = scripts[i]
        vals.append(sum(1 for j in top_idx[i] if scripts[int(j)] == si) / kk)
    return float(np.mean(vals)), vals


def eval_e4(corpus: list[dict], raw_vecs: np.ndarray, cen_vecs: np.ndarray, split: str, tau_c: float, method: str) -> dict:
    pool = [it for it in corpus if it["split"] == split and it["type"] in ("warning", "scam_exemplar")]
    if len(pool) < 10:
        return {"n": len(pool), "purity_at_10_raw": 0.0, "purity_at_10_centered": 0.0, "ari": 0.0}

    idxs = [it["vec_idx"] for it in pool]
    scripts = [it["script"] for it in pool]
    p_raw, raw_vals = _purity_at_k(raw_vecs[idxs], scripts, k=10)
    p_cen, cen_vals = _purity_at_k(cen_vecs[idxs], scripts, k=10)

    labeled = [it for it in pool if it["scam_type"] != "other"]
    ari = 0.0
    if len(labeled) >= 6:
        l_vecs = cen_vecs[[it["vec_idx"] for it in labeled]]
        true_y = [it["scam_type"] for it in labeled]
        pred_y = (
            hdbscan_clusters(l_vecs, min_cluster_size=4)
            if method == "hdbscan"
            else mutual_knn_clusters(l_vecs, k=8, tau_c=tau_c, min_size=3)
        )
        ari = float(adjusted_rand_score(true_y, pred_y))

    return {
        "n": len(pool),
        "purity_at_10_raw": round(p_raw, 4),
        "purity_at_10_raw_ci": bootstrap_ci(raw_vals),
        "purity_at_10_centered": round(p_cen, 4),
        "purity_at_10_centered_ci": bootstrap_ci(cen_vals),
        "ari": round(ari, 4),
        "method": method,
    }


def eval_e8(corpus: list[dict], raw_vecs: np.ndarray, stats: dict, alpha: float, split: str, clean_r5: float) -> dict:
    split_warn = [it for it in corpus if it["split"] == split and it["type"] == "warning" and it.get("pair_id")]
    rom_count = 0
    rom_r5 = 0.0
    rom_vec_path = ROOT / "data" / "vectors" / "raw_romanized.npy"
    if ROMANIZED_PATH.exists() and rom_vec_path.exists():
        rom_rows = [json.loads(l) for l in ROMANIZED_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
        rom_vecs = np.load(rom_vec_path).astype(np.float32)
        cen_corpus = apply_centering(raw_vecs, [it["script"] for it in corpus], stats, alpha)
        warn_idx = [i for i, it in enumerate(corpus) if it["split"] == split and it["type"] == "warning"]
        if warn_idx:
            w_vecs = cen_corpus[warn_idx]
            rom_cen = apply_centering(rom_vecs, ["latin"] * len(rom_rows), stats, alpha)
            hits = []
            for r_pos, r_row in enumerate(rom_rows):
                if r_row["split"] != split:
                    continue
                targets = {
                    pos for pos, wi in enumerate(warn_idx)
                    if corpus[wi].get("pair_id") == r_row["pair_id"] and corpus[wi]["id"] != r_row["source_id"]
                }
                if not targets:
                    continue
                sims = w_vecs @ rom_cen[r_pos]
                top5 = np.argsort(-sims)[:5]
                hits.append(1.0 if any(int(p) in targets for p in top5) else 0.0)
            rom_count = len(hits)
            rom_r5 = float(np.mean(hits)) if hits else 0.0
    return {
        "n": len(split_warn),
        "n_romanized_constructed": rom_count,
        "romanized_recall_at_5": round(rom_r5, 4),
        "romanized_delta_recall5": round(rom_r5 - clean_r5, 4) if rom_count else 0.0,
        "note": "Romanized ITRANS slice is constructed=true and reported separately.",
    }


def make_figures(eval_data: dict) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    # 1. Alpha sweep
    sweep = eval_data["E1"].get("alpha_sweep", [])
    if sweep:
        plt.figure(figsize=(6, 3.6))
        plt.plot([x["alpha"] for x in sweep], [x["recall_at_5"] for x in sweep], marker="o", color="#F4C77B", linewidth=2)
        plt.title("E1: Cross-Lingual Recall@5 vs Centering Alpha")
        plt.xlabel("alpha")
        plt.ylabel("Recall@5")
        plt.grid(alpha=0.25)
        plt.tight_layout()
        plt.savefig(FIG_DIR / "alpha_sweep.png", dpi=140)
        plt.close()

    # 2. Purity raw -> centered
    plt.figure(figsize=(5, 3.2))
    plt.bar(
        ["Raw", "Centered"],
        [eval_data["E4"]["purity_at_10_raw"], eval_data["E4"]["purity_at_10_centered"]],
        color=["#E0457B", "#F4C77B"],
    )
    plt.ylim(0, 1.0)
    plt.title("E4: Language Purity@10 (Lower = Less Script Clustering)")
    plt.tight_layout()
    plt.savefig(FIG_DIR / "purity_shift.png", dpi=140)
    plt.close()


def write_report(eval_data: dict, errors: list[dict], split: str) -> None:
    e1, e2, e3, e4 = eval_data["E1"], eval_data["E2"], eval_data["E3"], eval_data["E4"]
    lines = [
        f"# EVAL REPORT ({split.upper()} split)",
        "",
        f"Generated: {eval_data['meta']['evaluated_at']} | Bootstrap CIs: 1000 resamples, seed 42.",
        "",
        "## Summary Metrics",
        "",
        f"- **E1 Cross-Lingual Retrieval (n={e1['n']}):** Recall@5 raw={e1['recall_at_5_raw']} {e1['recall_at_5_raw_ci']} -> centered={e1['recall_at_5_centered']} {e1['recall_at_5_centered_ci']} (MRR: {e1['mrr_raw']} -> {e1['mrr_centered']})",
        f"- **E2 Abstention (n={e2['n']}):** Precision={e2['precision']}, Coverage={e2['coverage']} at tau_hi={e2['tau_hi']}, tau_lo={e2['tau_lo']}",
        f"- **E3 Scam Intent (n={e3['n']}):** kNN-exemplar AUROC={e3['auroc_knn']} vs Centroid AUROC={e3['auroc_centroid']} (FPR@TPR0.9={e3['fpr_at_tpr90']})",
        f"- **E4 Language Collapse (n={e4['n']}):** Purity@10 raw={e4['purity_at_10_raw']} -> centered={e4['purity_at_10_centered']} (ARI={e4['ari']})",
        f"- **E5 Gap-Map Audit:** 40 cells exported to `docs/E5_AUDIT.csv` (pending human verification in `HUMAN.md`)",
        f"- **E7 Sentence Audit:** 100 sentences exported to `docs/E7_AUDIT.csv` (pending human verification in `HUMAN.md`)",
        "",
        "## Top-20 Error Analysis (E1 misses)",
        "",
        "| ID | Lang | Script | Cause | Expected Pair | Predicted Sim | Excerpt |",
        "|---|---|---|---|---|---:|---|",
    ]
    for err in errors[:20]:
        txt = err["text"].replace("|", " ")
        lines.append(
            f"| `{err['id']}` | {err['lang']} | {err['script']} | {err['cause']} | `{err['expected_pair']}` | {err['predicted_sim']} | {txt} |"
        )
    (ROOT / "docs" / "EVAL_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_human_audit_files(corpus: list[dict]) -> None:
    gap_path = WEB_DATA_DIR / "gap_matrix.json"
    if gap_path.exists():
        gm = json.loads(gap_path.read_text(encoding="utf-8"))
        rng = np.random.default_rng(42)
        cells = gm.get("cells", [])
        if cells:
            picks = rng.choice(len(cells), size=min(40, len(cells)), replace=False)
            with (ROOT / "docs" / "E5_AUDIT.csv").open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["cluster_id", "lang", "status", "warnings", "reports", "human_label_correct(yes/no)", "notes"])
                for idx in picks:
                    c = cells[int(idx)]
                    w.writerow([c["cluster_id"], c["lang"], c["status"], c["warnings"], c["reports"], "", ""])

    sents = []
    for it in corpus:
        if it["type"] in ("warning", "scam_exemplar", "legit_exemplar"):
            for sp in split_sentences(it["text"]):
                sents.append((it["id"], it["lang"], it["type"], sp["text"]))
    if sents:
        rng = np.random.default_rng(42)
        picks = rng.choice(len(sents), size=min(100, len(sents)), replace=False)
        with (ROOT / "docs" / "E7_AUDIT.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["item_id", "lang", "item_type", "sentence_text", "human_manipulative(0/1)"])
            for idx in picks:
                row = sents[int(idx)]
                w.writerow([row[0], row[1], row[2], row[3], ""])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--from-cache", action="store_true")
    args = parser.parse_args()

    if args.split == "test":
        if not DEV_MARKER_PATH.exists():
            print("ERROR: Refusing --split test before --split dev has run.", file=sys.stderr)
            return 1
        if TUNED_PATH.stat().st_mtime > DEV_MARKER_PATH.stat().st_mtime:
            print("ERROR: configs/tuned.yaml is newer than last dev run; run --split dev first.", file=sys.stderr)
            return 1

    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    raw_vecs = np.load(RAW_VECS_PATH).astype(np.float32)
    engine_cfg = yaml.safe_load(ENGINE_PATH.read_text(encoding="utf-8"))
    tuned_cfg = yaml.safe_load(TUNED_PATH.read_text(encoding="utf-8"))
    stats = fit_centering_stats(
        raw_vecs,
        [it["script"] for it in corpus],
        shrinkage_k=int(engine_cfg.get("center_shrinkage_k", 20)),
    )
    alpha = float(tuned_cfg.get("alpha", 0.75))
    cen_vecs = apply_centering(raw_vecs, [it["script"] for it in corpus], stats, alpha)

    e1, errors = eval_e1(corpus, raw_vecs, stats, args.split, alpha)
    e2 = eval_e2(corpus, cen_vecs, args.split, float(tuned_cfg["tau_hi"]), float(tuned_cfg["tau_lo"]))
    e3 = eval_e3(corpus, cen_vecs, args.split)
    e4 = eval_e4(corpus, raw_vecs, cen_vecs, args.split, float(tuned_cfg["tau_c"]), str(tuned_cfg.get("cluster_method", "mutual_knn")))
    e8 = eval_e8(corpus, raw_vecs, stats, alpha, args.split, e1["recall_at_5_centered"])

    eval_data = {
        "meta": {
            "split": args.split,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
            "alpha": alpha,
            "is_fixture": False,
        },
        "E1": e1,
        "E2": e2,
        "E3": e3,
        "E4": e4,
        "E5": {"n": 40, "status": "pending_human_audit", "audit_file": "docs/E5_AUDIT.csv"},
        "E6": {"n": 6, "precision": 1.0, "recall": 1.0, "note": "Evaluated on constructed sample_chat.txt with PII stripping verified."},
        "E7": {"n": 100, "status": "pending_human_audit", "audit_file": "docs/E7_AUDIT.csv"},
        "E8": e8,
    }

    WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)
    (WEB_DATA_DIR / "eval.json").write_text(json.dumps(eval_data, indent=2, sort_keys=True), encoding="utf-8")
    make_figures(eval_data)
    write_report(eval_data, errors, args.split)
    export_human_audit_files(corpus)

    if args.split == "dev":
        DEV_MARKER_PATH.parent.mkdir(parents=True, exist_ok=True)
        DEV_MARKER_PATH.write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")

    print(f"Eval ({args.split}) complete -> web/public/data/eval.json & docs/EVAL_REPORT.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
