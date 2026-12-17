# HUMAN: items for Anuj

Ordered by importance.

1. **[Deploy live public URL on Vercel]** `vercel.json` is configured at the repo root (`outputDirectory: web/dist`). Sign in once and deploy:
   ```bash
   vercel login
   vercel --prod
   ```
   (Or import `https://github.com/Anuj-ml/Maun` in the Vercel dashboard — zero env vars required for snapshot mode, or set `PARAM2_API_KEY` if hosting the FastAPI server `server/app.py` via `Dockerfile`.)
2. **[Eval E5 & E7 human labels]** Review the 40 sampled gap cells in `docs/E5_AUDIT.csv` and 100 sampled sentences in `docs/E7_AUDIT.csv`.
3. **[Optional code-mixed samples]** Add natural Hinglish / regional code-mixed forwards to `data/static/codemixed_human.jsonl` for E8.
4. **[Optional Hindi UI copy review]** Review `web/src/i18n/hi.json` if Hindi UI strings are enabled.
