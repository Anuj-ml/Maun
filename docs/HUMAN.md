# HUMAN: items for Anuj

Ordered by importance.

1. **[HIGHEST PRIORITY — Blocks live Param 2 embeddings] Supply the Param 2 Embedding `base_url`:**
   - Look in your BharatGen Embeddathon API-access email or sign in at `https://techfest26.bharatgen.com/` and copy the `base_url` (everything before `/v1/embeddings`) into `configs/features.yaml` (`api_base_url: "..."`) and `docs/API_NOTES.md`.
   - Then run `python scripts/probe_api.py` (which reads `PARAM2_API_KEY` from `.env`) and `make all` to replace any remaining snapshot/unembedded items before the 6:00 PM IST API cutoff.
2. **[Eval E5 & E7 human labels]** Once P4 runs, review the 40 sampled gap-map cells (`E5`) and 100 sampled sentences (`E7`) exported for human verification.
3. **[Optional code-mixed samples]** Add any natural Hinglish / regional code-mixed scam forwards to `data/static/codemixed_human.jsonl` for `E8`.
4. **[Optional Hindi UI copy review]** Review `web/src/i18n/hi.json` if Hindi UI strings are enabled.
