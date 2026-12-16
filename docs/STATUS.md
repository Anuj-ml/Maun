# STATUS: Maun

- **Done:** P0 foundations (`.gitignore`, `.env` secret hygiene, repo skeleton, `audit_models.py` + pre-push hook, `embed.py` + `script.py` + unit tests, `contracts/*.schema.json` + fixtures, `data/static/` Census 2011 speakers, regions, names, scam rules). 6/6 tests pass, audit clean.
- **In progress:** P1 real data fetchers (`pipeline/fetch/`) while API `base_url` discovery is logged in `BLOCKERS.md` / `HUMAN.md`.
- **Next:** Run fetchers for PIB Fact Check, RBI Kehta Hai, CERT-In, Cyber Dost, fact-checkers, and Google News RSS across 23 languages; retry API endpoint discovery before finishing P1.
- **Blockers:** Param 2 hosted inference `base_url` not published publicly (`techfest26.bharatgen.com` is session-gated login). Logged in `docs/BLOCKERS.md` and `docs/HUMAN.md`.
