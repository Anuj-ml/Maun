# HUMAN: items for Anuj

Ordered by importance.

1. **[Confirm live Vercel deployment]** Production URL: `https://maun-xi.vercel.app/`. Frontend (`web` Vite service) and FastAPI backend (`api` service) deploy together as Vercel Services on one domain. `PARAM2_API_KEY` is set under **Project Settings → Environment Variables** (Production & Preview).
   - Open `https://maun-xi.vercel.app/api/health`; it should report `mode: "live"`. If it reports `mode: "snapshot"`, the secret is missing/stale — re-add it and redeploy. Without `PARAM2_API_KEY`, the same full-stack deployment cleanly serves snapshot mode.
2. **[Eval E5 & E7 human labels]** Review the 40 sampled gap cells in `docs/E5_AUDIT.csv` and 100 sampled sentences in `docs/E7_AUDIT.csv`.
3. **[Optional code-mixed samples]** Add natural Hinglish / regional code-mixed forwards to `data/static/codemixed_human.jsonl` for E8.
4. **[Optional Hindi UI copy review]** Review `web/src/i18n/hi.json` if Hindi UI strings are enabled.
