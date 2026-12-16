# BLOCKERS: Maun

- **[API Endpoint Discovery — Active]** `PARAM2_API_KEY` is configured in `.env`, and official BharatGen documentation (`https://bharatgen.com/blogs/introducing-param-2-embedding-model/`, `https://huggingface.co/bharatgenai/Param2-Embedding-1.4B`) specifies an OpenAI-compatible `/v1/embeddings` payload (`input`, `instruction`, `dimensions`). However, the public hosted inference `base_url` is not published on `bharatgen.com` or `bharatgen.com/events/techfest-2026/`:
  - `https://go.bharatgen.com/site-techfest-api-access` redirects to `https://techfest26.bharatgen.com/login` (sign-in portal for registered Embeddathon / Techfest participants).
  - Endpoints probed with `Bearer $PARAM2_API_KEY`, `X-API-Key`, `api-key`, `X-Auth-Token`:
    - `https://techfest26.bharatgen.com/{v1/embeddings,api/v1/embeddings,api/embeddings,embeddings,embed,api/embed}` → `403 {"detail":"Cross-site request blocked"}` without `Origin`, and `401 {"detail":"Not authenticated","login":"/login"}` with same-origin `Origin` (`/health` and `/api/health` return `200 {"status":"ok"}`).
    - `https://playground.bharatgen.com/{v1/embeddings,api/v1/embeddings,embed,api/embed}` → `401 {"detail":"Not authenticated","login":"/login"}` (with `Origin`).
    - `https://interim.bharatgen.com/*` → Cloudflare Access login page (`200`).
    - `https://preview.bharatgen.com/*`, `https://onboarding.bharatgen.com/*` → `404`.
    - `https://textdemo{,2,3,4}.bharatgen.com/*` → `525 SSL handshake failed` / timeout.
    - DNS checked for `api.bharatgen.{com,ai,in,org}`, `embed.bharatgen.com`, `embeddings.bharatgen.com`, `param.bharatgen.com`, `inference.bharatgen.com`, `gateway.bharatgen.com`, `models.bharatgen.com`, `litellm.bharatgen.com`, `embeddathon.bharatgen.com`, `api.bharatgen.ai`, `embed.bharatgen.ai` → no DNS records.
  - **What is needed:** The exact hosted `base_url` from the `techfest26.bharatgen.com` dashboard or BharatGen API-access email (see `docs/HUMAN.md`).
  - **Workaround / Plan:** Proceeding immediately with all non-API work (P0 repo skeleton, `audit_models.py`, contracts/fixtures, static data, `embed.py` with `MockEmbedder` for unit tests only, P1 real data scraping, P5 UI on fixtures). Will retry endpoint discovery before finishing P1.
