"""Warning-gap matrix computation across clusters x 23 languages."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

ROOT = Path(__file__).resolve().parents[2]
SPEAKERS_PATH = ROOT / "data" / "static" / "speakers.json"


def build_gap_matrix(
    clusters: Sequence[dict],
    *,
    speakers_path: Path = SPEAKERS_PATH,
) -> dict:
    """Compute warned/gap/nodata status per (cluster, language) with Census 2011 speakers."""
    speakers_raw = json.loads(speakers_path.read_text(encoding="utf-8"))["speakers"]
    languages = list(speakers_raw.keys())

    cluster_ids = [c["cluster_id"] for c in clusters]
    cells: list[dict] = []
    for cl in clusters:
        by_lang = cl.get("by_lang", {})
        for lang in languages:
            counts = by_lang.get(lang, {})
            w = int(counts.get("warnings", 0))
            r = int(counts.get("reports", 0))
            if w > 0:
                status = "warned"
            elif r > 0:
                status = "gap"
            else:
                status = "nodata"
            cells.append({
                "cluster_id": cl["cluster_id"],
                "lang": lang,
                "warnings": w,
                "reports": r,
                "status": status,
            })

    return {
        "clusters": cluster_ids,
        "languages": languages,
        "cells": cells,
        "speakers": {k: int(v) for k, v in speakers_raw.items()},
    }
