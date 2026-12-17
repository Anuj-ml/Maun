# API_NOTES: Param 2 Embedding

All facts below were empirically verified by live probe (`scripts/probe_api.py`, `2026-12-17`). The key lives only in `.env` as `PARAM2_API_KEY`.

## Facts (observed verbatim via live probe)

- Base URL / endpoint: `https://api-3cf4b59f.bharatgen.com/v1/embeddings`
- Model ID: `param2-embedding`
- Auth header format: `Authorization: Bearer $PARAM2_API_KEY`
- Request body example:
  ```json
  {
    "model": "param2-embedding",
    "input": ["आपका बैंक खाता बंद हो जाएगा"],
    "instruction": "Represent whether this message asks for urgent banking action.",
    "dimensions": 1024
  }
  ```
- Response body example (2048-d vector abbreviated):
  ```json
  {
    "model": "param2-embedding",
    "object": "list",
    "data": [
      {
        "object": "embedding",
        "index": 0,
        "embedding": [-0.013666185550391674, 0.02471145987510681, "... (2048 floats)"]
      }
    ],
    "usage": {
      "completion_tokens": 0,
      "prompt_tokens": 4,
      "total_tokens": 4,
      "completion_tokens_details": null,
      "prompt_tokens_details": null,
      "cost": 0.0004
    }
  }
  ```
- Max texts per request / max tokens per text: tested batch=32 (2.30s), batch=64 (4.37s), batch=128 (5.50s) all `200 OK`; pipeline uses `batch_size: 64`. Max tokens = 2048 (per model spec).
- Rate limit / quota: No rate-limit headers returned; temporary event-window access ending 6:00 PM IST, 17 Dec 2026 (cache everything).
- Default output dimension: `2048`

## Unverified claims confirmed by live probe (`scripts/probe_api.py`)

| Claim | Probe | Result |
|---|---|---|
| Accepts an `instruction` field that conditions the embedding | embed the same text with and without; compare vectors | **Confirmed (`200 OK`)**; `cos(no_inst, with_inst) = 0.838011` (`use_instruction: true`) |
| Matryoshka truncation via a `dimensions` parameter (2048/1024/512/256) | request each; check output length; compare truncated-vs-requested similarity | **Confirmed (`200 OK`)**; returned `1024/512/256`, `cos_vs_prefix = 1.000000` for all three (`use_matryoshka: true`) |
| Vectors returned L2-normalized | check norms | **Confirmed**; `L2_norm = 1.000000` |
| Cross-script sanity | Hindi vs Tamil same-meaning vs unrelated | **Confirmed**; same-meaning `0.9368`, unrelated `0.3985` |
| Romanized Hindi sanity | Devanagari vs Latin-script Hindi | **Confirmed**; `cos = 0.8977` |

## Decisions (`configs/features.yaml`)

```yaml
use_instruction: true
use_matryoshka: true
dims_full: 2048
batch_size: 64
api_base_url: https://api-3cf4b59f.bharatgen.com
api_endpoint: /v1/embeddings
model_id: param2-embedding
```
