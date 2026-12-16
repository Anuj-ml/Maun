# API_NOTES: Param 2 Embedding

**Anuj: fill the `TODO` fields from your API-access email before agents start.** Agents: never invent values; probe and record what you observe. The key lives only in `.env` as `PARAM2_API_KEY`.

## Facts (from official BharatGen docs + autonomous discovery)

- Model ID (Hugging Face / official blog): `bharatgenai/Param2-Embedding-1.4B` (1.42B params, Apache 2.0, 22 scheduled Indian languages + English).
- Official blog (`https://bharatgen.com/blogs/introducing-param-2-embedding-model/`): documents an OpenAI-style `/v1/embeddings` endpoint accepting `input`, `instruction`, and `dimensions` (2048 default; 1024/512/256 truncated); inputs up to 2048 tokens; similarity = dot product of L2-normalized embeddings.
- Hosted Base URL / endpoint: `TODO — BLOCKED` (public `go.bharatgen.com/site-techfest-api-access` points to `techfest26.bharatgen.com/login` behind session auth; see `docs/BLOCKERS.md` and `docs/HUMAN.md`).
- Auth header format: `Authorization: Bearer $PARAM2_API_KEY` (standard OpenAI-compatible bearer; unverified live until `base_url` is supplied).
- Request body example (from official blog):
  ```json
  {
    "input": ["भारत की राजधानी क्या है?"],
    "instruction": "Retrieve text based on user query.",
    "dimensions": 1024
  }
  ```
- Response body example: `TODO (pending live probe)`
- Max texts per request / max tokens per text: `2048 tokens` (blog); max texts/batch `TODO (pending live probe; default 32 per blog indexing benchmark)`
- Rate limit / quota: `TODO (pending live probe)`
- Default output dimension: `2048` (blog / model card)
- Access window: temporary; ends 6:00 PM IST, 17 Dec 2026 (cache everything).

## Unverified claims to confirm by probe (from third-party notes; may be wrong)

| Claim | Probe | Result |
|---|---|---|
| Accepts an `instruction` field that conditions the embedding | embed the same text with and without; compare vectors; check for a 4xx on the field | `TODO (pending live endpoint)` |
| Matryoshka truncation via a `dimensions` parameter (2048/1024/512/256) | request each; check output length; compare truncated-vs-requested similarity | `TODO (pending live endpoint)` |
| Vectors returned L2-normalized | check norms | `TODO (pending live endpoint)` |
| Cross-script sanity | cosine of a Hindi sentence vs its Tamil translation vs an unrelated Tamil sentence | `TODO (pending live endpoint)` |
| Romanized Hindi sanity | cosine of a Devanagari sentence vs its Latin-script version | `TODO (pending live endpoint)` |

## Decisions that follow the probe (write into `configs/features.yaml`)

```yaml
use_instruction: false   # set true only if the live probe confirms support
use_matryoshka: false    # set true only if the live probe confirms support
dims_full: 2048
batch_size: 32
```

If a feature is unsupported, delete its rows from the eval plan and any mention from the README and UI.
