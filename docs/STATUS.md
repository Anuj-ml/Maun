# STATUS: Maun

- **Done:**
  - P0 foundations (`audit_models.py`, pre-push hook, `embed.py` + cache + ledger, `script.py`, `contracts/`, static data).
  - P1 real corpus frozen at **12,391 items** (`data/processed/corpus.json` + `COVERAGE.md`): 6,784 warnings, 2,563 scam exemplars (12 non-other scam types), 315 legit exemplars, 2,729 reports across 13 languages, 691 cross-lingual pairs (271 test), 172 hard negatives (126 dev / 46 test), 80 romanized constructed items.
  - P3 engine modules (`center`, `scam_score`, `match`, `sentences`, `cluster`, `gap`, `lineage`, `layout`, `chat`, `embed_corpus`) + P4 eval scripts (`tune.py`, `run_all.py`).
  - P5 full web app V0–V5 built & visually verified at 390px and 1440px (0 console errors, self-hosted Noto Indic fonts, 35-state India GeoJSON, reference components).
  - P6 `server/app.py` with snapshot fallback (10/10 pytest passing) + GitHub Pages CI + Dockerfile + P7 `README.md` & `CREDITS.md`.
- **In progress:** Waiting on Param 2 API `base_url` to run live API probe (`scripts/probe_api.py`), P2 corpus embedding (`pipeline/maun/embed_corpus.py`), and P4 dev tuning + single test eval run.
- **Next:** Once `api_base_url` is set in `configs/features.yaml`: `python scripts/probe_api.py` → `python -m pipeline.maun.embed_corpus` → `python eval/tune.py` → `python eval/run_all.py --split dev` → `python eval/run_all.py --split test` → `python scripts/build_web_data.py` → `python scripts/make_readme_tables.py` → `cd web && npm run build`.
- **Blockers:** Param 2 hosted inference `base_url` behind `techfest26.bharatgen.com/login` (see `docs/BLOCKERS.md` & `docs/HUMAN.md`); Vercel deploy requires interactive device login (GitHub Pages workflow added).
