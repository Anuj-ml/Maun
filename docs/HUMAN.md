# HUMAN: items for Anuj

Ordered by importance.

1. **[Set `PARAM2_API_KEY` & claim/promote live Vercel full-stack deployment]** Both the frontend (`web/dist`) and FastAPI backend (`api/index.py` -> `server/app.py`, `/api/health`, `/api/check`, `/api/chat`) are configured in `vercel.json` + `requirements.txt`.
   - If you claim or deploy on Vercel (`vercel login && vercel --prod` or import `https://github.com/Anuj-ml/Maun`), add `PARAM2_API_KEY` under **Project Settings → Environment Variables** (Production & Preview) so live free-text checking runs on the deployed URL. Without `PARAM2_API_KEY`, the same full-stack deployment cleanly serves snapshot mode (`/api/health` returns `mode: "snapshot"`).
2. **[Eval E5 & E7 human labels]** Review the 40 sampled gap cells in `docs/E5_AUDIT.csv` and 100 sampled sentences in `docs/E7_AUDIT.csv`.
3. **[Optional code-mixed samples]** Add natural Hinglish / regional code-mixed forwards to `data/static/codemixed_human.jsonl` for E8.
4. **[Optional Hindi UI copy review]** Review `web/src/i18n/hi.json` if Hindi UI strings are enabled.
