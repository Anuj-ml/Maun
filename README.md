# Maun — Cross-Lingual Warning-Gap Map & Scam Forward Checker

> *"Scams speak every Indian language. Warnings don't."*

Maun maps where Indian digital scams are reported across languages without an indexed warning, and matches suspicious WhatsApp/SMS forwards to human-authored advisories across 22 scheduled Indian languages and English. **BharatGen Param 2 Embedding (`bharatgenai/Param2-Embedding-1.4B`) is the only AI model anywhere in the system** — there is no LLM, translator, language-ID classifier, or re-ranker, so Maun cannot hallucinate advice.

**Live full-stack demo: [https://maun-xi.vercel.app/](https://maun-xi.vercel.app/)** — Vite frontend and FastAPI `/api/check`, `/api/chat`, `/api/health` on one Vercel URL (`/api/health` reports `mode: live`). If the Param 2 key expires, the same URL degrades cleanly to precomputed snapshot results.

## Architecture

```
  User forward / WhatsApp .txt export
        │
        ▼ (PII stripped client/server-side: phones, emails, sender names)
  Unicode Script Range Detector (pipeline/maun/script.py — no lang-ID model)
        │
        ▼ (single model gateway, SHA-256 disk cache + JSONL call ledger)
  Param 2 Embedding (pipeline/maun/embed.py)
        │
        ▼ (script-level mean centering: normalize(v - α·μ_script))
  ┌─────────────────────────────────────────────────────────────────────┐
  │ • match.py      : pair-collapsed retrieval + calibrated abstention  │
  │ • scam_score.py : non-parametric kNN scam-vs-legit exemplar scoring │
  │ • sentences.py  : script-aware sentence manipulation heatmap        │
  │ • cluster/gap   : HDBSCAN / mutual-kNN clusters, gap matrix & Census  │
  │ • lineage.py    : cross-lingual variant chains + emerging flags     │
  │ • layout.py     : Procrustes-aligned raw vs centered UMAP galaxy    │
  └─────────────────────────────────────────────────────────────────────┘
        │
        ▼
  Static Vite + TypeScript UI (V0 Map · V1 Collapse · V2 Check · V3 Chat · V4 Lineage · V5 Proof)
  + FastAPI server/app.py (live Param 2 mode with automatic offline snapshot fallback)
```

## Run Offline from Cache

```bash
# 1. Install dependencies (requirements.txt is lean serverless runtime; add -r requirements-pipeline.txt for eval/data scripts)
pip install -r requirements-pipeline.txt

# 2. Audit compliance (zero forbidden AI imports/endpoints/secrets)
python scripts/audit_models.py

# 2. Rebuild frozen corpus, coverage stats, eval outputs (when cached vectors exist), and README tables
python scripts/build_web_data.py
python scripts/make_readme_tables.py

# 3. Build static web app (self-hosted fonts & data; zero third-party runtime requests)
cd web && npm install && npm run build

# 4. Run FastAPI server (auto-uses Snapshot mode if PARAM2_API_KEY / api_base_url is absent)
uvicorn server.app:app --host 0.0.0.0 --port 8000
```

## Rules Compliance

- **Single AI model:** Only `bharatgenai/Param2-Embedding-1.4B` via `pipeline/maun/embed.py`, enforced by `scripts/audit_models.py` and `.git/hooks/pre-push`.
- **Language detection:** Unicode script blocks only (`pipeline/maun/script.py`).
- **Privacy:** Chat exports are parsed in a browser Web Worker (`chatParser.worker.ts`) and stripped of phones, emails, and sender names before any request; `server/app.py` never logs or persists request text.
- **Honest abstention:** Never states *"this is safe"*. Abstains with *"No known warning matches this. That does not mean it is safe."* + National Cyber Crime Helpline **1930** / **cybercrime.gov.in**.

## Auto-Generated Ledger, Evaluation & Coverage

<!-- AUTO-GENERATED-TABLES:START -->
### Model Call Ledger (`data/ledger/api_calls.jsonl`)

Total API calls: **246** · Total texts embedded: **15443**

| Purpose | Calls | Texts | Dims | Instruction |
|---|---:|---:|---:|---|
| `corpus` | 108 | 6864 | 2048 | — |
| `exemplars` | 45 | 2874 | 2048 | — |
| `exemplars` | 45 | 2878 | 2048 | Represent whether this message asks the reader for money, credentials, or urgent action. |
| `probe` | 1 | 32 | 256 | — |
| `probe` | 1 | 32 | 512 | — |
| `probe` | 1 | 32 | 1024 | — |
| `query` | 2 | 2 | 2048 | — |
| `reports` | 43 | 2729 | 2048 | — |

### Evaluation Summary (`web/public/data/eval.json`)

| Task | Metric | Raw / Baseline | Centered / Ours | n |
|---|---|---:|---:|---:|
| E1 Cross-lingual retrieval | Recall@5 (95% CI) | 0.3708 [0.3491, 0.3942] | 0.4069 [0.384, 0.4303] | 1664 |
| E1 Cross-lingual retrieval | MRR | 0.2737 | 0.3142 | 1664 |
| E2 Abstention | Precision / Coverage | — | 0.4779 / 0.5097 | 1864 |
| E3 Scam intent | AUROC (Centroid vs kNN) | 0.9973 | 0.9976 | 182 |
| E3 Scam intent (instruction) | AUROC (Intent instruction) | 0.9973 | 1.0 | 182 |
| E4 Language collapse | Language Purity@10 | 0.3993 | 0.3698 | 3763 |
| E6 Chat scan (constructed) | Precision / Recall | — | 1.0 / 1.0 | 6 |
| E8 Romanized slice (constructed) | Recall@5 (Δ vs clean) | 0.4069 | 0.2424 (-0.1645) | 33 |

### Matryoshka Dimension Sweep (`E1`, centered)

| Dims | Recall@5 | MRR | FP16 Vector Size (MB) |
|---:|---:|---:|---:|
| 256 | 0.4026 | 0.2927 | 6.05 |
| 512 | 0.4032 | 0.2932 | 12.1 |
| 1024 | 0.4038 | 0.2918 | 24.2 |
| 2048 | 0.4069 | 0.2905 | 48.4 |

### Corpus Coverage (`data/processed/COVERAGE.md`)

# COVERAGE: Corpus Statistics

- Total items: **12391**
- Warnings: **6784**
- Scam exemplars: **2563** (spanning 12 non-other scam types)
- Legit exemplars: **315**
- Reports (news headlines): **2729**
- Cross-lingual pairs (`pair_id` >= 2 languages): **691** (test split: **271**)
- Hard-negative pairs: **172** (dev: 126, test: 46)
- Constructed romanized slice: **80** (`constructed: true`, reported separately)

| Code | Language | Warnings | Scam Exemplars | Legit Exemplars | Reports | Total |
|---|---|---:|---:|---:|---:|---:|
| `hi` | Hindi | 892 | 380 | 0 | 279 | 1551 |
| `bn` | Bengali | 747 | 294 | 0 | 269 | 1310 |
| `mr` | Marathi | 501 | 299 | 0 | 339 | 1139 |
| `te` | Telugu | 110 | 0 | 0 | 308 | 418 |
| `ta` | Tamil | 833 | 347 | 0 | 270 | 1450 |
| `gu` | Gujarati | 780 | 268 | 0 | 205 | 1253 |
| `ur` | Urdu | 399 | 299 | 0 | 22 | 720 |
| `kn` | Kannada | 0 | 0 | 0 | 30 | 30 |
| `or` | Odia | 420 | 0 | 0 | 100 | 520 |
| `ml` | Malayalam | 60 | 0 | 0 | 300 | 360 |
| `pa` | Punjabi | 354 | 282 | 0 | 234 | 870 |
| `as` | Assamese | 421 | 0 | 0 | 0 | 421 |
| `mai` | Maithili | 0 | 0 | 0 | 0 | 0 |
| `sat` | Santali | 0 | 0 | 0 | 0 | 0 |
| `ks` | Kashmiri | 0 | 0 | 0 | 0 | 0 |
| `ne` | Nepali | 0 | 0 | 0 | 20 | 20 |
| `sd` | Sindhi | 0 | 0 | 0 | 0 | 0 |
| `doi` | Dogri | 0 | 0 | 0 | 0 | 0 |
| `kok` | Konkani | 0 | 0 | 0 | 0 | 0 |
| `mni` | Manipuri | 123 | 0 | 0 | 0 | 123 |
| `brx` | Bodo | 0 | 0 | 0 | 0 | 0 |
| `sa` | Sanskrit | 0 | 0 | 0 | 0 | 0 |
| `en` | English | 1144 | 394 | 315 | 353 | 2206 |
<!-- AUTO-GENERATED-TABLES:END -->

## Limitations

- Languages without public fact-check or regional RSS feeds in our index remain explicitly marked `nodata` rather than padded.
- Headline gap speaker estimates sum Census 2011 mother-tongue (L1) speaker counts over languages marked `gap` for a cluster; state map fills show dominant language only.
- Constructed evaluation sets (`romanized_slice.jsonl`, `sample_chat.txt`) are labeled `constructed: true` and reported separately from natural corpus items.
- The deployed demo is at [https://maun-xi.vercel.app/](https://maun-xi.vercel.app/); live mode needs `PARAM2_API_KEY` set in Vercel (see `docs/HUMAN.md`). Pending human audit sheets: `docs/E5_AUDIT.csv`, `docs/E7_AUDIT.csv`.

## Credits

All data sources, fact-checkers, official agencies, static Census tables, map geometries, and self-hosted fonts are credited in [CREDITS.md](./CREDITS.md).
