# DECISIONS: Maun

Log autonomous defaults and schema/contract changes as one line each.

- `2026-12-17`: `.gitignore` includes `!.env.example` after `.env.*` so the template stays tracked while `.env` and secrets stay ignored.
- `2026-12-17`: Google News RSS editions that silently fall back to `feed_lang=hi` (`ur`, `kn`, `or`, `as`, `ne`, etc.) are filtered out by declared-language vs `script_of()` validation; `kn`, `or`, `ur`, `ne` are sourced from native RSS (`kannada.oneindia.com`, `dharitri.com`, `feeds.bbci.co.uk`).
- `2026-12-17`: Until real `data/vectors/raw_default.npy` lands, `web/public/data/` keeps the consistent contract fixture bundle so all V0-V5 views and `samples.json` IDs stay aligned, while `data/processed/corpus.json` holds the frozen 12,391-item real corpus.
- `2026-12-17`: Simplified `web/public/data/india_states.json` to 107 KB with top-3 largest rings per MultiPolygon sorted by planar area before striding and D3 spherical clockwise outer-ring winding.
- `2026-12-17`: Added static `web/public/api/health` snapshot fallback and `base: "./"` in Vite so static snapshot builds run with zero console errors at both `/` and GitHub Pages `/Maun/`.
- `2026-12-17`: Removed `.github/workflows/pages.yml` and added `vercel.json` at repo root (`outputDirectory: web/dist`) to standardize deployment on Vercel.
- `2026-12-17`: Set report-to-cluster attachment threshold `tau_r` in `scripts/build_web_data.py` to follow `max(0.45, tau_lo)` (without altering `eval/` tuning/metrics) so short RSS news headlines attach to warning clusters and surface real cross-lingual warning gaps (`tau_r=0.45`, 41 gap clusters).
- `2026-12-18`: Replaced single-project `vercel.json` with Vercel Services (`api` FastAPI at repo root + `web` Vite), top-level rewrites `/api/(.*)` → api and `/(.*)` → web, so one URL runs the full application instead of static files only.
- `2026-12-18`: User overrode the dark reference palette: app is light-first (`#F6F3EC` page, `#FFFDF8` surface, ink `#1C2534`). Refs are used for components and composition only; warned = amber `#9A5A12`/`#F2D9A4`, gap = rust `#B23A46` + dither, no data = grey `#E6E9ED`.
