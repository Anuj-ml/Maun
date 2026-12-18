# STATUS: Maun

- **Done:**
  - P0–P4: Frozen **12,391-item** real corpus, all real `param2-embedding` vectors + SHA-256 disk cache + ledger (`246` calls, `15,443` texts), dev tuning (`alpha=1.0`, `tau_hi=0.575`, `tau_lo=0.435`, `hdbscan`), single test eval (`E1 Recall@5 0.3708 -> 0.4069`, `E2 Prec 0.4779 / Cov 0.5097`, `E3 AUROC kNN 0.9976 / inst 1.0`, `E4 Purity@10 0.3993 -> 0.3698`, `E8 Romanized 0.2424`).
  - P5: V0–V5 built with real 12,391-item data, `41` warning-gap clusters (`tau_r=0.45`), `14` test samples across `11` scripts; Playwright audit green (`1440×900` & `390×844`, `0` console errors).
  - P6–P7: Full-stack Vercel config (`vercel.json`, `api/index.py`, lean `requirements.txt` + `requirements-pipeline.txt`, `/tmp` read-only FS fallback in `embed.py`), live `api/index.py` verified (`mode: live`, `check` & `chat` `snapshot_mode: False`), offline `10/10` pytest passing, `audit_models.py` green, `README.md` synced.
- **In progress:** Verifying live mode on the production Vercel deployment (`https://maun-xi.vercel.app/`); health first returned snapshot after the first deploy, so `PARAM2_API_KEY` was re-entered and a fresh deploy is being checked.
- **Next:** Confirm `/api/health` reports `mode: live` and free-text `/api/check` returns live results; then E5/E7 audits.
- **Blockers:** None. 2FA for the deploy was completed by Anuj; secret set in Vercel project env vars (Production + Preview).
