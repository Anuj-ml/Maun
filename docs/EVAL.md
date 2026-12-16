# EVAL: protocol (Lane B)

The evaluation is a scored deliverable and the proof of the "cross-lingual geometry" claim. Honest numbers beat flattering ones.

## Rules

- Splits are frozen (`DATA.md` §4). Tune thresholds and α on **dev** only (`eval/tune.py` → `configs/tuned.yaml`). Report **test** numbers from a single run of `eval/run_all.py --split test`.
- Every table reports n (sample size). Report confidence intervals (bootstrap, 1000 resamples, seed 42) for headline metrics.
- Constructed data (romanized slice, sample chat) is reported separately and labeled.
- Include failures: `docs/EVAL_REPORT.md` has a top-20 error analysis with a likely cause per case (e.g. short text, code-mixed, near-duplicate scam types).
- No test-set peeking: `eval/run_all.py` refuses `--split test` if `configs/tuned.yaml` is newer than the last dev run, to force a dev rerun first.

## Tasks and metrics

| ID | Task | Data | Metrics | Variants |
|---|---|---|---|---|
| E1 | Cross-lingual retrieval | queries = `scam_exemplar`/claims; targets = `warning` with same `pair_id` in another language | Recall@1, @5, MRR; matrix by query script × target script; same-language vs cross-language | raw vs centered; α sweep; group = script vs language; dims sweep and instruction on/off **only if supported** |
| E2 | Abstention | in-scope queries (have a warning) vs out-of-scope (genuine notices, non-scam `report` headlines, random sentences) | Precision/recall of "answered"; accuracy–coverage curve; chosen τ_hi/τ_lo | with/without centering |
| E3 | Scam-intent | held-out `scam_exemplar` vs `legit_exemplar` + constructed hard negatives | AUROC, AP, FPR @ TPR 0.9; per-script breakdown | single-centroid baseline vs kNN-exemplar (ours) vs instruction variant; trivial baseline: message length |
| E4 | Clustering | warnings + exemplars with `pair_id`/`scam_type` | Pairwise P/R/F1, ARI; **language purity@10** (fraction of 10 nearest neighbors in the same script) | raw vs centered; CC vs HDBSCAN |
| E5 | Gap-map audit | 40 random (cluster, language) cells | Human-judged precision of `gap` and `warned` labels | see `HUMAN.md` |
| E6 | Chat scan | constructed labeled chat (disclosed) | Message-level P/R for scam flag; group purity | PII-strip on/off sanity |
| E7 | Sentence heatmap | 100 sentences human-labeled manipulative / not | P/R at τ_s | see `HUMAN.md` |
| E8 | Robustness | romanized slice (constructed), human code-mixed set, typo noise (random char drops) | Δ Recall@5 vs clean | |

## Headline numbers the README and V1/V5 must show

1. E4 language purity@10: raw vs centered (drives the Language Collapse chapter).
2. E1 Recall@5 cross-language, raw vs centered, with CIs.
3. E2 coverage at chosen τ and precision when answering.
4. E3 AUROC and FPR@TPR0.9 vs the centroid baseline.
5. Corpus coverage table (languages × types) from `COVERAGE.md`.

## Outputs

- `web/public/data/eval.json` (all tasks, all variants, CIs, n).
- `docs/EVAL_REPORT.md` (auto-generated tables + error analysis + figures in `docs/figures/`).
- `scripts/make_readme_tables.py` renders README tables from `eval.json` and `ledger.json`. Never hand-edit numbers.

## Feature-conditional work

If `API_NOTES.md` confirms Matryoshka dimensions → run the dims sweep (e.g. 256/512/1024/full), report Recall@5, payload size, and latency per dim. If `instruction` is supported → E3 variant B and an E1 with/without instruction. If unsupported → omit those rows entirely and remove any mention from README and UI.
