#!/usr/bin/env python3
"""Live P0 API probe for BharatGen Param 2 Embedding.

Reads PARAM2_API_KEY from .env and api_base_url from configs/features.yaml (or PARAM2_API_BASE_URL).
Never prints the raw API key. Records observed capabilities into configs/features.yaml.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx
import numpy as np
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
FEATURES_PATH = ROOT / "configs" / "features.yaml"


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def main() -> int:
    load_dotenv(ROOT / ".env")
    cfg = yaml.safe_load(FEATURES_PATH.read_text(encoding="utf-8")) or {}
    api_key = os.environ.get("PARAM2_API_KEY", "").strip()
    base_url = (
        (sys.argv[1] if len(sys.argv) > 1 else "")
        or os.environ.get("PARAM2_API_BASE_URL", "").strip()
        or str(cfg.get("api_base_url", "")).strip()
    )
    endpoint = str(cfg.get("api_endpoint", "/v1/embeddings"))
    model_id = str(cfg.get("model_id", "bharatgenai/Param2-Embedding-1.4B"))

    if not api_key or not base_url:
        print("ERROR: PARAM2_API_KEY or api_base_url missing.", file=sys.stderr)
        return 1

    url = base_url.rstrip("/") + "/" + endpoint.lstrip("/")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "MaunProbe/1.0",
    }

    with httpx.Client(timeout=20.0) as client:
        # 1. Basic probe
        r1 = client.post(url, json={"input": ["आपका बैंक खाता बंद हो जाएगा"], "model": model_id}, headers=headers)
        print("Basic status:", r1.status_code)
        r1.raise_for_status()
        d1 = r1.json()
        v1 = np.array(d1["data"][0]["embedding"], dtype=np.float32)
        dims_full = len(v1)
        norm1 = float(np.linalg.norm(v1))
        print(f"dims_full={dims_full}, L2_norm={norm1:.6f}, keys={list(d1.keys())}")

        # 2. Instruction probe
        r_inst = client.post(
            url,
            json={
                "input": ["आपका बैंक खाता बंद हो जाएगा"],
                "model": model_id,
                "instruction": "Represent whether this message asks for urgent banking action.",
            },
            headers=headers,
        )
        use_instruction = False
        if r_inst.status_code == 200:
            v_inst = np.array(r_inst.json()["data"][0]["embedding"], dtype=np.float32)
            cos_inst = cosine(v1, v_inst)
            use_instruction = cos_inst < 0.9999
            print(f"Instruction status=200, cos(no_inst, with_inst)={cos_inst:.6f}, supported={use_instruction}")
        else:
            print(f"Instruction status={r_inst.status_code}, unsupported")

        # 3. Matryoshka probe
        use_matryoshka = False
        for d in [1024, 512, 256]:
            rd = client.post(
                url,
                json={"input": ["आपका बैंक खाता बंद हो जाएगा"], "model": model_id, "dimensions": d},
                headers=headers,
            )
            if rd.status_code == 200:
                vd = np.array(rd.json()["data"][0]["embedding"], dtype=np.float32)
                trunc_cos = cosine(v1[:d], vd) if len(vd) == d else -1.0
                print(f"Dims={d}: returned={len(vd)}, cos_vs_prefix={trunc_cos:.6f}")
                if len(vd) == d:
                    use_matryoshka = True
            else:
                print(f"Dims={d}: status={rd.status_code}")

        # 4. Cross-script & Romanized sanity
        texts = [
            "आपका केवाईसी अपडेट न करने पर बैंक खाता बंद हो जाएगा",
            "உங்கள் கேஒய்சி புதுப்பிக்காவிட்டால் வங்கி கணக்கு முடக்கப்படும்",
            "आज शाम दिल्ली में बारिश होने की संभावना है",
            "aapka kyc update na karne par bank khata band ho jayega",
        ]
        rs = client.post(url, json={"input": texts, "model": model_id}, headers=headers)
        rs.raise_for_status()
        vecs = [np.array(row["embedding"], dtype=np.float32) for row in sorted(rs.json()["data"], key=lambda x: x["index"])]
        print(f"Cross-script hi-ta same meaning: {cosine(vecs[0], vecs[1]):.4f}")
        print(f"Cross-script hi-ta unrelated:    {cosine(vecs[0], vecs[2]):.4f}")
        print(f"Romanized hi-hi_latn:            {cosine(vecs[0], vecs[3]):.4f}")

    cfg["api_base_url"] = base_url.rstrip("/")
    cfg["use_instruction"] = use_instruction
    cfg["use_matryoshka"] = use_matryoshka
    cfg["dims_full"] = dims_full
    FEATURES_PATH.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")
    print("Updated configs/features.yaml:", json.dumps(cfg))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
