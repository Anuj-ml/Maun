# STATUS: Maun

- **Done:**
  - P0–P4: Frozen **12,391-item** real corpus, all real `param2-embedding` vectors + SHA-256 disk cache + ledger (`246` calls, `15,443` texts), dev tuning (`alpha=1.0`, `tau_hi=0.575`, `tau_lo=0.435`, `hdbscan`), single test eval (`E1 Recall@5 0.3708 -> 0.4069`, `E2 Prec 0.4779 / Cov 0.5097`, `E3 AUROC kNN 0.9976 / inst 1.0`, `E4 Purity@10 0.3993 -> 0.3698`, `E8 Romanized 0.2424`).
  - P5: V0–V5 built with real 12,391-item data, `41` warning-gap clusters (`tau_r=0.45`), `14` test samples across `11` scripts; Playwright audit green (`1440×900` & `390×844`, `0` console errors).
  - P6–P7: Full-stack Vercel config (`vercel.json`, `api/index.py`, lean `requirements.txt` + `requirements-pipeline.txt`, `/tmp` read-only FS fallback in `embed.py`), live `api/index.py` verified (`mode: live`, `check` & `chat` `snapshot_mode: False`), offline `10/10` pytest passing, `audit_models.py` green, `README.md` synced.
- **Done (extra):** Full-stack Vercel Services deploy at `https://maun-xi.vercel.app/` — `web` (Vite) + `api` (FastAPI) on one domain. Verified `/api/health` `mode: live` with all engine files bundled, `/api/check` live match (5 matches, `snapshot_mode: false`), `/api/chat` live (7 timeline items, 6 groups), frontend loads with real data and 0 console errors.
- **In progress:** E5/E7 human audits.
- **Next:** If the BharatGen key expires after the hackathon, reissue `PARAM2_API_KEY` in Vercel env vars; the same deployment degrades cleanly to snapshot mode meanwhile.
- **Blockers:** None.
