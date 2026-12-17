"""Single model gateway for BharatGen Param 2 Embedding.

All model API calls MUST route through this module.
Supports SHA-256 disk caching, JSONL API call accounting, and strict MockEmbedder isolation.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Sequence

import httpx
import numpy as np
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
FEATURES_PATH = ROOT / "configs" / "features.yaml"
DEFAULT_CACHE_DIR = ROOT / "data" / "vectors" / "cache"
DEFAULT_LEDGER_PATH = ROOT / "data" / "ledger" / "api_calls.jsonl"

VALID_PURPOSES = {"corpus", "exemplars", "reports", "query", "sentences", "chat", "probe"}


def load_features(path: Path = FEATURES_PATH) -> dict:
    if not path.exists():
        return {
            "use_instruction": False,
            "use_matryoshka": False,
            "dims_full": 2048,
            "batch_size": 32,
            "api_base_url": "https://api-3cf4b59f.bharatgen.com",
            "api_endpoint": "/v1/embeddings",
            "model_id": "param2-embedding",
        }
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def cache_key(model_id: str, dims: int, instruction: str | None, text: str) -> str:
    payload = f"{model_id}|{dims}|{instruction or ''}|{text}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _l2_normalize(arr: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    return (arr / norms).astype(np.float32)


def _validate_vectors(arr: np.ndarray, expected_dim: int) -> np.ndarray:
    if arr.ndim != 2:
        raise ValueError(f"Expected 2D embedding array, got shape {arr.shape}")
    if arr.shape[1] != expected_dim:
        raise ValueError(f"Dimension mismatch: expected {expected_dim}, got {arr.shape[1]}")
    if np.isnan(arr).any() or np.isinf(arr).any():
        raise ValueError("Embedding array contains NaN or Inf values")
    return _l2_normalize(arr.astype(np.float32))


class MockEmbedder:
    """Deterministic hash-based embedder strictly for unit/plumbing tests.

    Tagged with is_mock=True. Never write MockEmbedder outputs to data/vectors/.
    """

    is_mock: bool = True
    tag: str = "MOCK"

    def __init__(self, dims: int = 2048) -> None:
        self.dims = dims

    def __call__(
        self,
        texts: Sequence[str],
        instruction: str | None = None,
        dims: int | None = None,
    ) -> np.ndarray:
        out_dim = dims or self.dims
        vecs = np.zeros((len(texts), out_dim), dtype=np.float32)
        for i, text in enumerate(texts):
            seed_bytes = hashlib.sha256(f"{instruction or ''}|{text}".encode("utf-8")).digest()
            seed = int.from_bytes(seed_bytes[:8], "little")
            rng = np.random.default_rng(seed)
            vecs[i] = rng.standard_normal(out_dim, dtype=np.float32)
        return _l2_normalize(vecs)


def _append_ledger(
    ledger_path: Path,
    *,
    purpose: str,
    n_texts: int,
    dims: int,
    instruction: str | None,
    batch_texts: Sequence[str],
    model_id: str,
    is_mock: bool = False,
) -> None:
    try:
        ledger_path.parent.mkdir(parents=True, exist_ok=True)
        target_path = ledger_path
    except OSError:
        fallback_dir = Path("/tmp/maun_ledger")
        fallback_dir.mkdir(parents=True, exist_ok=True)
        target_path = fallback_dir / ledger_path.name
    batch_hash = hashlib.sha256("\n".join(batch_texts).encode("utf-8")).hexdigest()
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "purpose": purpose,
        "model_id": model_id,
        "n_texts": n_texts,
        "dims": dims,
        "instruction": instruction,
        "batch_sha256": batch_hash,
    }
    if is_mock:
        entry["tag"] = "MOCK"
    try:
        with target_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
    except OSError:
        pass


def _call_param2_api(
    texts: Sequence[str],
    *,
    api_key: str,
    base_url: str,
    endpoint: str,
    model_id: str,
    instruction: str | None,
    dims: int | None,
    use_instruction: bool,
    use_matryoshka: bool,
    timeout_s: float = 30.0,
    max_retries: int = 4,
) -> np.ndarray:
    url = base_url.rstrip("/") + "/" + endpoint.lstrip("/")
    body: dict = {"input": list(texts), "model": model_id}
    if use_instruction and instruction:
        body["instruction"] = instruction
    if use_matryoshka and dims is not None:
        body["dimensions"] = int(dims)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "MaunPipeline/1.0",
    }

    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            with httpx.Client(timeout=timeout_s) as client:
                resp = client.post(url, json=body, headers=headers)
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise httpx.HTTPStatusError(
                        f"HTTP {resp.status_code}",
                        request=resp.request,
                        response=resp,
                    )
                resp.raise_for_status()
                payload = resp.json()
                data = sorted(payload["data"], key=lambda item: item.get("index", 0))
                arr = np.asarray([row["embedding"] for row in data], dtype=np.float32)
                return arr
        except Exception as exc:
            last_err = exc
            if attempt < max_retries - 1:
                time.sleep(min(2.0**attempt, 8.0))
    raise RuntimeError(f"Param 2 Embedding API call failed after {max_retries} attempts: {last_err}")


def embed(
    texts: Iterable[str],
    purpose: str,
    instruction: str | None = None,
    dims: int | None = None,
    *,
    cache_dir: Path | None = None,
    ledger_path: Path | None = None,
    backend: Callable[[Sequence[str], str | None, int | None], np.ndarray] | None = None,
    features: dict | None = None,
) -> np.ndarray:
    """Embed texts using disk cache + single Param 2 Embedding gateway.

    Raises RuntimeError if uncached texts exist and no live API endpoint/key is configured
    (unless an explicit backend like MockEmbedder is injected for tests).
    """
    if purpose not in VALID_PURPOSES:
        raise ValueError(f"Invalid purpose '{purpose}'; must be one of {sorted(VALID_PURPOSES)}")

    text_list = list(texts)
    cfg = features or load_features()
    model_id = str(cfg.get("model_id", "param2-embedding"))
    use_instruction = bool(cfg.get("use_instruction", False))
    use_matryoshka = bool(cfg.get("use_matryoshka", False))
    dims_full = int(cfg.get("dims_full", 2048))
    batch_size = int(cfg.get("batch_size", 32))
    target_dims = int(dims) if (dims is not None and (use_matryoshka or backend is not None)) else dims_full
    eff_instruction = instruction if (use_instruction or backend is not None) else None

    if not text_list:
        return np.zeros((0, target_dims), dtype=np.float32)

    is_mock = bool(getattr(backend, "is_mock", False))
    cdir = cache_dir or DEFAULT_CACHE_DIR
    lpath = ledger_path or DEFAULT_LEDGER_PATH

    if is_mock and cache_dir is None:
        raise ValueError("MockEmbedder cannot write to the production cache directory; pass a temp cache_dir.")

    runtime_cache = Path("/tmp/maun_cache") if os.environ.get("VERCEL") else cdir
    try:
        runtime_cache.mkdir(parents=True, exist_ok=True)
    except OSError:
        runtime_cache = Path("/tmp/maun_cache")
        runtime_cache.mkdir(parents=True, exist_ok=True)

    keys = [cache_key(model_id, target_dims, eff_instruction, t) for t in text_list]
    cached_vecs: dict[str, np.ndarray] = {}
    missing_indices: list[int] = []

    for idx, key in enumerate(keys):
        if key in cached_vecs:
            continue
        vec_file = cdir / f"{key}.npy"
        if not vec_file.exists() and runtime_cache != cdir:
            vec_file = runtime_cache / f"{key}.npy"
        if vec_file.exists():
            vec = np.load(vec_file).astype(np.float32)
            if vec.shape == (target_dims,) and not np.isnan(vec).any():
                cached_vecs[key] = vec
                continue
        missing_indices.append(idx)

    # Deduplicate missing texts within this call so identical texts embed once
    unique_missing_keys: list[str] = []
    unique_missing_texts: list[str] = []
    seen_missing: set[str] = set()
    for idx in missing_indices:
        k = keys[idx]
        if k not in seen_missing:
            seen_missing.add(k)
            unique_missing_keys.append(k)
            unique_missing_texts.append(text_list[idx])

    if unique_missing_texts:
        load_dotenv(ROOT / ".env")
        api_key = os.environ.get("PARAM2_API_KEY", "").strip()
        base_url = os.environ.get("PARAM2_API_BASE_URL", "").strip() or str(cfg.get("api_base_url", "")).strip()
        endpoint = str(cfg.get("api_endpoint", "/v1/embeddings"))

        if backend is None and (not api_key or not base_url):
            raise RuntimeError(
                "Param 2 Embedding API base URL or PARAM2_API_KEY missing and cache miss occurred "
                f"({len(unique_missing_texts)} uncached texts)."
            )

        for start in range(0, len(unique_missing_texts), batch_size):
            batch_texts = unique_missing_texts[start : start + batch_size]
            batch_keys = unique_missing_keys[start : start + batch_size]

            if backend is not None:
                raw_arr = backend(batch_texts, eff_instruction, target_dims)
            else:
                raw_arr = _call_param2_api(
                    batch_texts,
                    api_key=api_key,
                    base_url=base_url,
                    endpoint=endpoint,
                    model_id=model_id,
                    instruction=eff_instruction,
                    dims=target_dims,
                    use_instruction=use_instruction,
                    use_matryoshka=use_matryoshka,
                )

            norm_arr = _validate_vectors(raw_arr, target_dims)
            _append_ledger(
                lpath,
                purpose=purpose,
                n_texts=len(batch_texts),
                dims=target_dims,
                instruction=eff_instruction,
                batch_texts=batch_texts,
                model_id=model_id,
                is_mock=is_mock,
            )
            for k, vec in zip(batch_keys, norm_arr):
                try:
                    np.save(runtime_cache / f"{k}.npy", vec.astype(np.float16))
                except OSError:
                    pass
                cached_vecs[k] = vec

    out = np.stack([cached_vecs[k] for k in keys], axis=0).astype(np.float32)
    return _validate_vectors(out, target_dims)
