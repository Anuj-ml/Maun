"""Unit tests for pipeline/maun/embed.py cache and ledger behavior."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from pipeline.maun.embed import MockEmbedder, embed


def test_embed_caches_and_logs_once(tmp_path: Path) -> None:
    calls = {"n": 0}
    mock = MockEmbedder(dims=64)

    def counting_backend(texts, instruction, dims):
        calls["n"] += 1
        return mock(texts, instruction, dims)

    counting_backend.is_mock = True  # type: ignore[attr-defined]

    cache_dir = tmp_path / "cache"
    ledger_path = tmp_path / "api_calls.jsonl"
    features = {
        "use_instruction": True,
        "use_matryoshka": True,
        "dims_full": 64,
        "batch_size": 2,
        "model_id": "test-model",
    }

    texts = ["hello scam", "नमस्ते"]
    v1 = embed(
        texts,
        purpose="probe",
        dims=64,
        cache_dir=cache_dir,
        ledger_path=ledger_path,
        backend=counting_backend,
        features=features,
    )
    assert calls["n"] == 1
    assert v1.shape == (2, 64)
    assert np.allclose(np.linalg.norm(v1, axis=1), 1.0, atol=1e-5)

    # Second identical call hits disk cache: 0 backend calls, ledger still has 1 entry
    v2 = embed(
        texts,
        purpose="probe",
        dims=64,
        cache_dir=cache_dir,
        ledger_path=ledger_path,
        backend=counting_backend,
        features=features,
    )
    assert calls["n"] == 1
    assert np.allclose(v1, v2, atol=1e-3)  # float16 disk cache precision

    entries = [json.loads(line) for line in ledger_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(entries) == 1
    assert entries[0]["n_texts"] == 2
    assert entries[0]["purpose"] == "probe"
    assert "hello scam" not in json.dumps(entries[0])  # never logs raw text
