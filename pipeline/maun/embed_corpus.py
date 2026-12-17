"""P2: Embed frozen corpus.json into data/vectors/ via embed.py (single model gateway)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

from pipeline.maun.embed import embed, load_features

ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = ROOT / "data" / "processed" / "corpus.json"
ROMANIZED_PATH = ROOT / "data" / "processed" / "romanized_slice.jsonl"
VECTORS_DIR = ROOT / "data" / "vectors"
ENGINE_PATH = ROOT / "configs" / "engine.yaml"


def _purpose_for_item(item_type: str) -> str:
    if item_type == "report":
        return "reports"
    if item_type in ("scam_exemplar", "legit_exemplar"):
        return "exemplars"
    return "corpus"


def main() -> int:
    if not CORPUS_PATH.exists():
        raise FileNotFoundError(f"{CORPUS_PATH} missing; run scripts/build_web_data.py --corpus-only first.")

    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    features = load_features()
    engine_cfg = yaml.safe_load(ENGINE_PATH.read_text(encoding="utf-8"))
    dims_full = int(features.get("dims_full", 2048))
    model_id = str(features.get("model_id", "bharatgenai/Param2-Embedding-1.4B"))

    # Group by purpose so ledger accurately accounts corpus vs exemplars vs reports
    out_vecs = np.zeros((len(corpus), dims_full), dtype=np.float32)
    for purpose in ("corpus", "exemplars", "reports"):
        idxs = [i for i, it in enumerate(corpus) if _purpose_for_item(it["type"]) == purpose]
        if not idxs:
            continue
        texts = [corpus[i]["text"] for i in idxs]
        vecs = embed(texts, purpose=purpose, dims=dims_full, features=features)
        out_vecs[idxs] = vecs

    VECTORS_DIR.mkdir(parents=True, exist_ok=True)
    np.save(VECTORS_DIR / "raw_default.npy", out_vecs.astype(np.float16))
    meta = {
        "model_id": model_id,
        "dims": dims_full,
        "instruction": None,
        "created": datetime.now(timezone.utc).isoformat(),
        "n": len(corpus),
    }
    (VECTORS_DIR / "raw_default.meta.json").write_text(json.dumps(meta, indent=2, sort_keys=True), encoding="utf-8")

    # Feature-conditional variants (only if API probe confirmed support)
    if features.get("use_instruction"):
        inst = str(engine_cfg.get("intent_instruction"))
        ex_idxs = [i for i, it in enumerate(corpus) if it["type"] in ("scam_exemplar", "legit_exemplar")]
        if ex_idxs:
            inst_vecs = embed([corpus[i]["text"] for i in ex_idxs], purpose="exemplars", instruction=inst, dims=dims_full, features=features)
            np.save(VECTORS_DIR / "raw_intent_exemplars.npy", inst_vecs.astype(np.float16))
            (VECTORS_DIR / "raw_intent_exemplars.meta.json").write_text(
                json.dumps({"model_id": model_id, "dims": dims_full, "instruction": inst, "n": len(ex_idxs), "indices": ex_idxs}, indent=2),
                encoding="utf-8",
            )

    if features.get("use_matryoshka"):
        # Probe confirmed cos(prefix[:d], requested dimensions=d) == 1.000000
        for d in (1024, 512, 256):
            sliced = out_vecs[:, :d].astype(np.float32)
            norms = np.linalg.norm(sliced, axis=1, keepdims=True)
            norms = np.where(norms == 0, 1.0, norms)
            mat_vecs = (sliced / norms).astype(np.float16)
            np.save(VECTORS_DIR / f"raw_d{d}.npy", mat_vecs)
            (VECTORS_DIR / f"raw_d{d}.meta.json").write_text(
                json.dumps({"model_id": model_id, "dims": d, "instruction": None, "derived_from": "raw_default", "n": len(corpus)}, indent=2),
                encoding="utf-8",
            )
        # Also run one live 32-item Matryoshka API batch for ledger/latency proof
        sample_32 = [it["text"] for it in corpus[:32]]
        for d in (1024, 512, 256):
            embed(sample_32, purpose="probe", dims=d, features=features)

    # Romanized constructed slice
    if ROMANIZED_PATH.exists():
        rom_rows = [json.loads(l) for l in ROMANIZED_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
        if rom_rows:
            rom_vecs = embed([r["text"] for r in rom_rows], purpose="corpus", dims=dims_full, features=features)
            np.save(VECTORS_DIR / "raw_romanized.npy", rom_vecs.astype(np.float16))
            (VECTORS_DIR / "raw_romanized.meta.json").write_text(
                json.dumps({"model_id": model_id, "dims": dims_full, "instruction": None, "constructed": True, "n": len(rom_rows)}, indent=2),
                encoding="utf-8",
            )

    print(f"Embedded corpus ({len(corpus)} items, dims={dims_full}) -> data/vectors/raw_default.npy")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
