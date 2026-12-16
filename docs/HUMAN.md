# HUMAN: items for Anuj

Ordered by importance.

1. **[CRITICAL — Blocks P2 real embeddings & P4 real eval before 6:00 PM IST cutoff] Supply Param 2 Embedding `base_url` and run P2–P4:**
   - Sign in at `https://techfest26.bharatgen.com/` or check your BharatGen Embeddathon API-access email for the inference `base_url`.
   - Put it in `configs/features.yaml` (`api_base_url: "https://..."`). `PARAM2_API_KEY` is already in `.env`.
   - Then run:
     ```bash
     python scripts/probe_api.py
     python -m pipeline.maun.embed_corpus
     python eval/tune.py
     python eval/run_all.py --split dev
     python eval/run_all.py --split test
     python scripts/build_web_data.py
     python scripts/make_readme_tables.py
     cd web && npm run build
     ```
2. **[Enable public demo URL]** In GitHub repo `Anuj-ml/Maun` → **Settings → Pages → Source: GitHub Actions**. `.github/workflows/pages.yml` is already committed and will publish `https://anuj-ml.github.io/Maun/` automatically (or run `vercel login && cd web && vercel --prod`).
3. **[Eval E5 & E7 human labels]** Once `eval/run_all.py --split test` runs, label the 40 sampled gap cells in `docs/E5_AUDIT.csv` and 100 sampled sentences in `docs/E7_AUDIT.csv`.
4. **[Optional code-mixed samples]** Add natural Hinglish / regional code-mixed forwards to `data/static/codemixed_human.jsonl` for E8.
