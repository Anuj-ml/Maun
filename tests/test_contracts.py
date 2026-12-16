"""Validate contract schemas and fixtures."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "contracts"
FIX_DIR = SCHEMA_DIR / "fixtures"

PAIRS = [
    ("corpus.schema.json", "corpus.json"),
    ("clusters.schema.json", "clusters.json"),
    ("gap_matrix.schema.json", "gap_matrix.json"),
    ("layout.schema.json", "layout_raw.json"),
    ("layout.schema.json", "layout_centered.json"),
    ("lineage.schema.json", "lineage.json"),
    ("samples.schema.json", "samples.json"),
    ("eval.schema.json", "eval.json"),
    ("ledger.schema.json", "ledger.json"),
]


def test_fixtures_match_schemas() -> None:
    for schema_name, data_name in PAIRS:
        schema = json.loads((SCHEMA_DIR / schema_name).read_text(encoding="utf-8"))
        data = json.loads((FIX_DIR / data_name).read_text(encoding="utf-8"))
        jsonschema.validate(instance=data, schema=schema)


def test_static_languages_complete() -> None:
    speakers = json.loads((ROOT / "data" / "static" / "speakers.json").read_text(encoding="utf-8"))["speakers"]
    names = json.loads((ROOT / "data" / "static" / "lang_names.json").read_text(encoding="utf-8"))
    regions = json.loads((ROOT / "data" / "static" / "lang_regions.json").read_text(encoding="utf-8"))["languages"]
    assert len(speakers) == 23
    assert set(speakers.keys()) == set(names.keys()) == set(regions.keys())
