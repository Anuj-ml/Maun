#!/usr/bin/env python3
"""Merge processed JSONLs into frozen corpus.json, COVERAGE.md, and web/public/data/*.json."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import yaml

from pipeline.fetch.common import PROCESSED_DIR, write_jsonl
from pipeline.fetch.hard_negatives import build_hard_negatives, build_romanized_slice, split_of
from pipeline.maun.center import apply_centering, fit_centering_stats, save_centering_stats
from pipeline.maun.cluster import build_clusters
from pipeline.maun.gap import build_gap_matrix
from pipeline.maun.layout import compute_layouts
from pipeline.maun.lineage import build_lineage
from pipeline.maun.match import WarningMatcher
from pipeline.maun.scam_score import ScamScorer
from pipeline.maun.sentences import split_sentences

VECTORS_DIR = ROOT / "data" / "vectors"
LEDGER_PATH = ROOT / "data" / "ledger" / "api_calls.jsonl"
WEB_DATA_DIR = ROOT / "web" / "public" / "data"
STATIC_DIR = ROOT / "data" / "static"


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_corpus() -> list[dict]:
    sources = [
        PROCESSED_DIR / "factcheck_warnings.jsonl",
        PROCESSED_DIR / "gov_warnings.jsonl",
        PROCESSED_DIR / "factcheck_exemplars.jsonl",
        PROCESSED_DIR / "scam_exemplars.jsonl",
        PROCESSED_DIR / "legit_exemplars.jsonl",
        PROCESSED_DIR / "reports.jsonl",
    ]
    raw_items: list[dict] = []
    seen_ids: set[str] = set()
    for p in sources:
        for row in load_jsonl(p):
            rid = row["id"]
            if rid in seen_ids:
                continue
            seen_ids.add(rid)
            raw_items.append(row)

    # Deterministic order before assigning vec_idx and frozen split
    raw_items.sort(key=lambda r: (r["type"], r["lang"], r["id"]))

    corpus: list[dict] = []
    for idx, row in enumerate(raw_items):
        split_key = row.get("pair_id") or row["id"]
        corpus.append({
            "id": row["id"],
            "type": row["type"],
            "lang": row["lang"],
            "script": row["script"],
            "text": row["text"][:300],
            "source": row["source"],
            "url": row["url"],
            "date": row.get("date"),
            "verdict": row.get("verdict"),
            "scam_type": row.get("scam_type") or "other",
            "pair_id": row.get("pair_id"),
            "split": split_of(split_key),
            "constructed": bool(row.get("constructed", False)),
            "vec_idx": idx,
        })

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    (PROCESSED_DIR / "corpus.json").write_text(
        json.dumps(corpus, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    return corpus


def write_coverage_md(corpus: list[dict], hard_negatives: list[dict], romanized: list[dict]) -> None:
    lang_names = json.loads((STATIC_DIR / "lang_names.json").read_text(encoding="utf-8"))
    by_lang_type: dict[str, Counter] = defaultdict(Counter)
    for it in corpus:
        by_lang_type[it["lang"]][it["type"]] += 1

    pair_langs: dict[str, set[str]] = defaultdict(set)
    pair_splits: dict[str, str] = {}
    for it in corpus:
        if it.get("pair_id"):
            pair_langs[it["pair_id"]].add(it["lang"])
            pair_splits[it["pair_id"]] = it["split"]
    cross_pairs = [pid for pid, lgs in pair_langs.items() if len(lgs) >= 2]
    cross_test = sum(1 for pid in cross_pairs if pair_splits[pid] == "test")

    scam_types = sorted({it["scam_type"] for it in corpus if it["type"] in ("warning", "scam_exemplar") and it["scam_type"] != "other"})
    hn_dev = sum(1 for p in hard_negatives if p["split"] == "dev")
    hn_test = sum(1 for p in hard_negatives if p["split"] == "test")

    lines = [
        "# COVERAGE: Corpus Statistics",
        "",
        f"- Total items: **{len(corpus)}**",
        f"- Warnings: **{sum(1 for it in corpus if it['type'] == 'warning')}**",
        f"- Scam exemplars: **{sum(1 for it in corpus if it['type'] == 'scam_exemplar')}** (spanning {len(scam_types)} non-other scam types)",
        f"- Legit exemplars: **{sum(1 for it in corpus if it['type'] == 'legit_exemplar')}**",
        f"- Reports (news headlines): **{sum(1 for it in corpus if it['type'] == 'report')}**",
        f"- Cross-lingual pairs (`pair_id` >= 2 languages): **{len(cross_pairs)}** (test split: **{cross_test}**)",
        f"- Hard-negative pairs: **{len(hard_negatives)}** (dev: {hn_dev}, test: {hn_test})",
        f"- Constructed romanized slice: **{len(romanized)}** (`constructed: true`, reported separately)",
        "",
        "| Code | Language | Warnings | Scam Exemplars | Legit Exemplars | Reports | Total |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for code, meta in lang_names.items():
        c = by_lang_type.get(code, Counter())
        tot = sum(c.values())
        lines.append(
            f"| `{code}` | {meta['en']} | {c['warning']} | {c['scam_exemplar']} | {c['legit_exemplar']} | {c['report']} | {tot} |"
        )

    (PROCESSED_DIR / "COVERAGE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def summarize_ledger() -> dict:
    if not LEDGER_PATH.exists():
        return {"total_calls": 0, "total_texts": 0, "by_purpose": []}
    rows = [json.loads(l) for l in LEDGER_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if r.get("tag") != "MOCK"]
    grouped: dict[tuple[str, int, str | None], dict] = {}
    for r in rows:
        key = (r["purpose"], int(r["dims"]), r.get("instruction"))
        g = grouped.setdefault(
            key,
            {"purpose": r["purpose"], "n_calls": 0, "n_texts": 0, "dims": int(r["dims"]), "instruction": r.get("instruction")},
        )
        g["n_calls"] += 1
        g["n_texts"] += int(r["n_texts"])
    by_purpose = sorted(grouped.values(), key=lambda x: (x["purpose"], x["dims"]))
    return {
        "total_calls": sum(g["n_calls"] for g in by_purpose),
        "total_texts": sum(g["n_texts"] for g in by_purpose),
        "by_purpose": by_purpose,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus-only", action="store_true")
    parser.add_argument("--reuse-layout", action="store_true")
    args = parser.parse_args()

    corpus = build_corpus()
    hard_negs = build_hard_negatives(corpus)
    write_jsonl(PROCESSED_DIR / "hard_negatives.jsonl", hard_negs)
    romanized = build_romanized_slice(corpus)
    write_jsonl(PROCESSED_DIR / "romanized_slice.jsonl", romanized)
    write_coverage_md(corpus, hard_negs, romanized)

    WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)
    (WEB_DATA_DIR / "ledger.json").write_text(
        json.dumps(summarize_ledger(), indent=2, sort_keys=True),
        encoding="utf-8",
    )

    if args.corpus_only:
        print(f"Built data/processed/corpus.json ({len(corpus)} items) + COVERAGE.md.")
        return 0

    raw_vec_path = VECTORS_DIR / "raw_default.npy"
    raw_meta_path = VECTORS_DIR / "raw_default.meta.json"
    if not raw_vec_path.exists() or not raw_meta_path.exists():
        print("Real vectors not found in data/vectors/raw_default.npy; keeping consistent web/public/data/ bundle.")
        return 0

    (WEB_DATA_DIR / "corpus.json").write_text(
        json.dumps(corpus, ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )

    meta = json.loads(raw_meta_path.read_text(encoding="utf-8"))
    if meta.get("tag") == "MOCK" or meta.get("is_mock"):
        raise RuntimeError("Refusing MOCK vectors in build_web_data.py!")

    raw_vecs = np.load(raw_vec_path).astype(np.float32)
    if len(raw_vecs) != len(corpus):
        raise RuntimeError(f"Vector count {len(raw_vecs)} != corpus count {len(corpus)}")

    engine_cfg = yaml.safe_load((ROOT / "configs" / "engine.yaml").read_text(encoding="utf-8"))
    tuned_cfg = yaml.safe_load((ROOT / "configs" / "tuned.yaml").read_text(encoding="utf-8"))

    stats = fit_centering_stats(
        raw_vecs,
        [it["script"] for it in corpus],
        shrinkage_k=int(engine_cfg.get("center_shrinkage_k", 20)),
    )
    save_centering_stats(VECTORS_DIR / "centering.json", stats)

    alpha = float(tuned_cfg.get("alpha", 0.75))
    cen_vecs = apply_centering(raw_vecs, [it["script"] for it in corpus], stats, alpha)
    np.save(VECTORS_DIR / "centered_default.npy", cen_vecs.astype(np.float16))

    tau_r = float(engine_cfg.get("cluster_tau_r", 0.45))
    if "tau_r" in tuned_cfg:
        tau_r = min(tau_r, float(tuned_cfg["tau_r"]))
    tau_r = max(tau_r, float(tuned_cfg.get("tau_lo", 0.435)))
    clusters, _ = build_clusters(
        corpus,
        cen_vecs,
        method=str(tuned_cfg.get("cluster_method", "mutual_knn")),
        knn_k=int(engine_cfg.get("cluster_knn_k", 8)),
        tau_c=float(tuned_cfg.get("tau_c", 0.68)),
        tau_r=tau_r,
        min_size=int(engine_cfg.get("cluster_min_size", 3)),
    )
    (WEB_DATA_DIR / "clusters.json").write_text(json.dumps(clusters, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    gap_matrix = build_gap_matrix(clusters)
    (WEB_DATA_DIR / "gap_matrix.json").write_text(json.dumps(gap_matrix, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    lineage = build_lineage(clusters, corpus, cen_vecs, tau_lo=float(tuned_cfg.get("tau_lo", 0.56)))
    (WEB_DATA_DIR / "lineage.json").write_text(json.dumps(lineage, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    raw_layout_path = WEB_DATA_DIR / "layout_raw.json"
    cen_layout_path = WEB_DATA_DIR / "layout_centered.json"
    corpus_ids = [it["id"] for it in corpus]
    reuse_ok = False
    if args.reuse_layout and raw_layout_path.exists() and cen_layout_path.exists():
        lr = json.loads(raw_layout_path.read_text(encoding="utf-8"))
        lc = json.loads(cen_layout_path.read_text(encoding="utf-8"))
        if lr.get("ids") == corpus_ids and lc.get("ids") == corpus_ids:
            reuse_ok = True
    if not reuse_ok:
        layout_raw, layout_cen = compute_layouts(
            corpus,
            raw_vecs,
            cen_vecs,
            n_neighbors=int(engine_cfg.get("umap_n_neighbors", 15)),
            min_dist=float(engine_cfg.get("umap_min_dist", 0.1)),
            seed=int(engine_cfg.get("seed", 42)),
        )
        raw_layout_path.write_text(json.dumps(layout_raw, sort_keys=True), encoding="utf-8")
        cen_layout_path.write_text(json.dumps(layout_cen, sort_keys=True), encoding="utf-8")

    # Precompute >=12 snapshot samples across >=8 scripts from test split
    matcher = WarningMatcher(
        corpus,
        cen_vecs,
        stats,
        alpha=alpha,
        tau_hi=float(tuned_cfg.get("tau_hi", 0.72)),
        tau_lo=float(tuned_cfg.get("tau_lo", 0.56)),
    )
    scorer = ScamScorer.from_corpus(corpus, cen_vecs)
    seen_scripts: set[str] = set()
    picked_items: list[dict] = []
    # Prefer non-warning scam_exemplar on test split (no self-match) & non-other scam_types first, across >=8 scripts
    test_scams = sorted(
        [it for it in corpus if it["split"] == "test" and it["type"] == "scam_exemplar"],
        key=lambda it: (it["scam_type"] == "other", it["id"]),
    )
    test_warns = sorted(
        [it for it in corpus if it["split"] == "test" and it["type"] == "warning"],
        key=lambda it: (it["scam_type"] == "other", it["id"]),
    )
    test_legit = [it for it in corpus if it["split"] == "test" and it["type"] == "legit_exemplar"]
    for pool in (test_scams, test_warns):
        for it in pool:
            if it["script"] not in seen_scripts:
                seen_scripts.add(it["script"])
                picked_items.append(it)
            if len(picked_items) >= 12:
                break
        if len(picked_items) >= 12:
            break
    if len(picked_items) < 12:
        picked_ids = {x["id"] for x in picked_items}
        for it in test_scams:
            if it["id"] not in picked_ids:
                picked_items.append(it)
                picked_ids.add(it["id"])
            if len(picked_items) >= 12:
                break
    for it in test_legit[:2]:
        picked_items.append(it)

    picked_samples: list[dict] = []
    for it in picked_items:
        q_vec = cen_vecs[it["vec_idx"]]
        mres = matcher.match_vector(q_vec, it["script"])
        sres = scorer.score_vector(q_vec)
        sents = [
            {
                "text": sp["text"],
                "start": sp["start"],
                "end": sp["end"],
                "score": round(float(sres["risk"]), 4),
                "type": sres["best_type"] if sres["risk"] >= float(tuned_cfg.get("tau_s", 0.08)) else None,
                "advisory_id": mres["matches"][0]["id"] if mres["matches"] else None,
            }
            for sp in split_sentences(it["text"], min_tokens=3, min_chars=15)
        ]
        scam_tag = "official / non-scam" if it["type"] == "legit_exemplar" else (
            it["scam_type"].replace("_", " ") if it["scam_type"] != "other" else mres["status"]
        )
        picked_samples.append({
            "id": f"smp_{it['id']}",
            "label": f"{it['lang'].upper()} · {scam_tag} ({'constructed' if it['constructed'] else 'test'})",
            "text": it["text"],
            "script": it["script"],
            "result": {
                "status": mres["status"],
                "matches": mres["matches"],
                "pair_versions": mres["pair_versions"],
                "scam_scores": sres["scam_scores"],
                "sentences": sents,
                "neighbors": mres["neighbors"],
            },
        })
    if picked_samples:
        (WEB_DATA_DIR / "samples.json").write_text(json.dumps(picked_samples, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    print(f"Built full web/public/data artifacts ({len(corpus)} items, {len(clusters)} clusters, {len(picked_samples)} samples).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
