# HUMAN: items for Anuj

Ordered by importance.

1. **[Confirm live Vercel deployment]** Production URL: `https://maun-xi.vercel.app/`. Frontend (`web` Vite service) and FastAPI backend (`api` service) deploy together as Vercel Services on one domain. `PARAM2_API_KEY` is set under **Project Settings → Environment Variables** (Production & Preview).
   - Open `https://maun-xi.vercel.app/api/health`; it currently reports `mode: "live"`. If the BharatGen key is revoked after the hackathon, live embedding fails and the API cleanly falls back to snapshot results (`snapshot_mode: true`) — no code change needed. Reissue `PARAM2_API_KEY` in Vercel env vars to restore live mode.
2. **[Eval E5 & E7 human labels]** Review the 40 sampled gap cells in `docs/E5_AUDIT.csv` and 100 sampled sentences in `docs/E7_AUDIT.csv`.
3. **[Optional code-mixed samples]** Add natural Hinglish / regional code-mixed forwards to `data/static/codemixed_human.jsonl` for E8.
4. **[Optional Hindi UI copy review]** Review `web/src/i18n/hi.json` if Hindi UI strings are enabled.
