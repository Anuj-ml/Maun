"""Build evaluation hard-negative pairs (3 kinds per DATA.md §4) + deterministic romanized slice."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

from pipeline.fetch.common import PROCESSED_DIR, write_jsonl

ROOT = Path(__file__).resolve().parents[2]


def split_of(key: str) -> str:
    """Deterministic 60% dev / 40% test split by pair_id (or id)."""
    h = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) % 100
    return "dev" if h < 60 else "test"


def build_hard_negatives(corpus: list[dict]) -> list[dict]:
    """Produce >=90 labeled hard-negative pairs across 3 kinds (60+ dev, 30+ test)."""
    scams = [it for it in corpus if it["type"] in ("scam_exemplar", "warning") and (it.get("scam_type") or "other") != "other"]
    legits = [it for it in corpus if it["type"] == "legit_exemplar"]
    by_type: dict[str, list[dict]] = {}
    for it in scams:
        by_type.setdefault(it["scam_type"], []).append(it)

    pairs: list[dict] = []

    # Kind 1: Genuine official notices vs scam warnings/exemplars (same domain/org theme)
    for i, lg in enumerate(legits[:110]):
        if not scams:
            break
        sc = scams[(i * 7) % len(scams)]
        key = f"hn1_{lg['id']}_{sc['id']}"
        pairs.append({
            "pair_key": key,
            "kind": "genuine_notice_vs_scam",
            "a_id": sc["id"],
            "b_id": lg["id"],
            "a_text": sc["text"],
            "b_text": lg["text"],
            "label": 0,
            "split": sc.get("split") or split_of(sc.get("pair_id") or sc["id"]),
            "constructed": False,
        })

    # Kind 2: Different scams with similar surface (e.g. digital_arrest vs parcel_customs, kyc_freeze vs upi_refund_qr)
    confusable_pairs = [
        ("digital_arrest", "parcel_customs"),
        ("kyc_freeze", "aadhaar_pan_update"),
        ("upi_refund_qr", "kyc_freeze"),
        ("electricity_disconnect", "fake_challan_apk"),
        ("investment_task", "job_task"),
        ("fake_govt_scheme", "lottery_prize"),
    ]
    for t1, t2 in confusable_pairs:
        l1 = by_type.get(t1, [])
        l2 = by_type.get(t2, [])
        for i in range(min(10, len(l1), len(l2))):
            a, b = l1[i], l2[i]
            key = f"hn2_{a['id']}_{b['id']}"
            pairs.append({
                "pair_key": key,
                "kind": "similar_surface_different_scam",
                "a_id": a["id"],
                "b_id": b["id"],
                "a_text": a["text"],
                "b_text": b["text"],
                "label": 0,
                "split": a.get("split") or split_of(a.get("pair_id") or a["id"]),
                "constructed": False,
            })

    # Kind 3: Same scam type, different facts (real items with different dates/orgs/claims)
    for st, items in sorted(by_type.items()):
        if len(items) < 2:
            continue
        for i in range(min(6, len(items) // 2)):
            a = items[2 * i]
            b = items[2 * i + 1]
            if a.get("pair_id") and a.get("pair_id") == b.get("pair_id"):
                continue
            key = f"hn3_{a['id']}_{b['id']}"
            pairs.append({
                "pair_key": key,
                "kind": "same_scam_different_facts",
                "a_id": a["id"],
                "b_id": b["id"],
                "a_text": a["text"],
                "b_text": b["text"],
                "label": 0,
                "split": a.get("split") or split_of(a.get("pair_id") or a["id"]),
                "constructed": False,
            })

    return pairs


def build_romanized_slice(corpus: list[dict], limit: int = 80) -> list[dict]:
    """Rule-based Devanagari -> ITRANS Latin transliteration (labeled constructed=True)."""
    dev_items = [
        it for it in corpus
        if it["script"] == "devanagari" and it["type"] in ("warning", "scam_exemplar") and it.get("pair_id")
    ]
    out: list[dict] = []
    for it in dev_items[:limit]:
        rom = transliterate(it["text"], sanscript.DEVANAGARI, sanscript.ITRANS)
        rom = re.sub(r"\s+", " ", rom).strip()[:300]
        if len(rom) < 15:
            continue
        out.append({
            "id": f"rom_{it['id']}",
            "source_id": it["id"],
            "type": it["type"],
            "lang": f"{it['lang']}-Latn",
            "script": "latin",
            "text": rom,
            "source": f"{it['source']} (ITRANS transliterated)",
            "url": it["url"],
            "date": it["date"],
            "verdict": it["verdict"],
            "scam_type": it["scam_type"],
            "pair_id": it["pair_id"],
            "split": it["split"],
            "constructed": True,
            "scheme": "ITRANS",
        })
    return out
