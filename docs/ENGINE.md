# ENGINE: algorithms (Lane B)

Only Param 2 vectors + plain math. All tunables live in `configs/engine.yaml`; `eval/tune.py` writes dev-tuned values to `configs/tuned.yaml`. Fixed seed = 42.

## 0. Modules

`embed.py` · `script.py` · `center.py` · `match.py` · `scam_score.py` · `sentences.py` · `cluster.py` · `gap.py` · `lineage.py` · `layout.py` · `chat.py`

## 1. `embed.py` (the only model gateway)

`embed(texts, purpose, instruction=None, dims=None) -> ndarray[float32, L2-normalized]`
- Read endpoint/auth/limits from `docs/API_NOTES.md` values via `.env` + `configs/features.yaml`.
- Cache by `sha256(model|dims|instruction|text)`; only uncached texts hit the API. Batch to the documented limit. Retry with exponential backoff; respect rate limits.
- Append every call to `data/ledger/api_calls.jsonl`. `purpose` ∈ `corpus|exemplars|reports|query|sentences|chat|probe`.
- `MockEmbedder` (deterministic hash vectors) exists ONLY for plumbing tests. Mock outputs are tagged `MOCK`, never written to `data/vectors/`, and `build_web_data.py` refuses them.
- Verify at startup: returned dim matches request; vectors normalized; NaN check.

## 2. `script.py`

`script_of(text)`: majority-vote over letter Unicode ranges → `devanagari, bengali (covers Assamese), gurmukhi, gujarati, odia, tamil, telugu, kannada, malayalam, arabic (Urdu/Kashmiri/Sindhi), olchiki (Santali), meeteimayek, latin, mixed`. Latin is ambiguous (English vs romanized Indic): treat as bucket `latin`.

## 3. `center.py`: language-cone debiasing

Same-language texts sit closer than same-meaning cross-language texts. Remove the per-group offset:
`ṽ = normalize(v − α·μ_g)` with `μ_g` = mean vector of group g.
- **Group = script** by default (queries have no known language; no language-ID allowed). Ablation: group = declared language for corpus items (queries fall back to script).
- Shrinkage for small groups: `μ_g' = (n·μ_g + k·μ_global)/(n+k)`, k=20.
- Compute μ over `warning + exemplar + report` items only (not queries). Save to `data/vectors/centering.json` (statistics, not a model).
- Tune α ∈ {0, .25, .5, .75, 1} on dev by E1 Recall@5; keep α=0 as the reported baseline.

## 4. `match.py`: claim → warning with abstention

1. Embed query (purpose `query`), center with its script group.
2. Cosine vs all `warning` vectors (centered). Collapse by `pair_id` (all language versions of one advisory are one result; keep the max score). Return top-5.
3. Status: `match` if top1 ≥ τ_hi · `weak` if τ_lo ≤ top1 < τ_hi · `abstain` if top1 < τ_lo.
4. Thresholds tuned on dev (maximize F0.5 of "answered AND correct", with out-of-scope queries counted as wrong if answered). Do not touch on test.
5. Return, in the user's script if available, the version of the advisory in that script first; else nearest readable (hi/en); always list other language versions (`pair_versions`).
6. **Evidence receipts:** top-3 neighbors from *other* scripts with their similarity.

## 5. `scam_score.py`: intent, not topic (non-parametric)

A genuine "KYC update" bank notice is topically close to a KYC scam. Avoid a single legit centroid.
- For type k: `s_k(v) = mean(top-3 cos(v, scam_exemplar_k)) − mean(top-3 cos(v, legit_exemplar_all))`.
- `risk(v) = max_k s_k(v)`; flag if above a dev-tuned threshold; output top-3 types.
- Never output "safe". Low risk = "no scam pattern detected", shown with the same caveat.
- No trained classifier (no logistic regression, etc.). Scalar threshold only.
- **If `instruction` is supported:** variant B embeds queries AND exemplars with an intent instruction (e.g. "Represent whether this message asks the reader for money, credentials or urgent action"). Both sides of any comparison must share the same instruction. Run as ablation (E3). Ship whichever wins on dev.

## 6. `sentences.py`: manipulation heatmap

- Split with a regex covering `. ? ! । ۔ ॥ \n` (script-aware; keep numbers/URLs intact).
- Skip fragments <4 tokens or <25 chars. Batch-embed all sentences in one call (purpose `sentences`).
- Score each by §5; highlight if ≥ τ_s (dev-tuned). Return `{text,start,end,score,type,advisory_id}`; UI shows the score, and leaves sub-threshold sentences unhighlighted (no forced highlights).

## 7. `cluster.py`: scam clusters

- Pool: `warning + scam_exemplar` (+ `report` assigned afterwards). Centered vectors.
- Mutual kNN graph (k=8) with edge if cosine ≥ τ_c, then connected components; compare with HDBSCAN on dev (E4), keep the better.
- Cluster `scam_type` = majority of members' source-derived `scam_type` (no model labels). Medoid = member with the highest sum of cosines.
- Assign `report` items to a cluster if their mean top-3 cosine to cluster members ≥ τ_r (dev-tuned for precision). Others stay unassigned.
- Emit `clusters.json`.

## 8. `gap.py`: warning-gap matrix

For each (cluster, language): `warnings` = count of `warning` items; `reports` = count of assigned `report` items. Status per `SPEC.md` §7. Add `speakers` from static data. Headline stat per cluster = sum of speakers over `gap` languages (label: "estimated, index-based").

## 9. `lineage.py`

Within a cluster, sort items by `date` (skip null). Edge from each item to its most-similar *earlier* item in a *different* language; `sim_delta` = that cosine. `emerging` = items assigned to the cluster whose best `warning` cosine < τ_lo (same scam family, no matching warning).

## 10. `layout.py`

UMAP (cosine, n_neighbors=15, min_dist=0.1, seed=42) on raw vectors and on centered vectors → 2 layouts. Align centered to raw via orthogonal Procrustes so the morph between them is smooth. Normalize to [-1,1]. Emit both JSONs. If Matryoshka is supported, also lay out from 256-d and compare structure (note in E1 dims sweep).

## 11. `chat.py`: WhatsApp export scan

1. Parse both formats (Android `dd/mm/yy, hh:mm - Name: msg`, iOS `[dd/mm/yy, hh:mm:ss] Name: msg`; handle 12/24h, multiline messages, `<Media omitted>`, system lines). Unit-test on 6 constructed samples.
2. **Strip PII before any API call:** phone numbers, emails, and the sender name. Replace with tokens; keep a local map only in memory.
3. Candidates: messages ≥60 chars, or containing a URL/number/"forwarded"/"Forwarded many times". Dedupe by hash.
4. Batch embed (purpose `chat`) → `match.py` + `scam_score.py` per message.
5. Group candidates by cluster/pair (cosine ≥ τ_c). Output timeline rows `{ts, sender_token, text, status, matches, type, group_id}` and group summaries ("forwarded 7× in 4 languages").

## 12. Determinism and speed

Seeds fixed; sort before hashing; JSON dumps with sorted keys. `make all` rebuilds everything from cache in a single command and must yield byte-identical outputs on rerun (excluding timestamps).
