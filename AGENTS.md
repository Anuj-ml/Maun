# AGENTS.md: Maun build rules (read first, every session)

**Maun** is a cross-lingual warning-gap map and scam/rumor checker for India. Param 2 Embedding is the ONLY AI model inside it.
Tagline: *"Scams speak every Indian language. Warnings don't."*

Read order: `AGENTS.md` → `docs/SPEC.md` → `docs/TASKS.md` → `docs/STATUS.md` (create if missing) → docs for your lane (`DATA.md`, `ENGINE.md`, `EVAL.md`, `UI.md`). API facts live in `docs/API_NOTES.md`.
**Frontend lane:** also open and look at every image in `docs/refs/` (they are the visual source of truth; `docs/refs/README.md` explains which *piece* to take from each). Do not design from the text alone.

---

## 1. Non-negotiables (breaking any of these can disqualify the project)

1. **Param 2 Embedding is the only AI model.** No LLM, translation, language-ID, OCR, ASR/TTS, other embedding model, re-ranker, or trained classifier. This applies at runtime AND in any script that produces shipped data (labels, translations, eval sets, UI strings from a model at runtime). Scalar thresholds and plain algorithms (cosine, kNN, UMAP, clustering, regex) are fine.
2. **One choke point for model calls:** `pipeline/maun/embed.py`. Every call is logged to `data/ledger/api_calls.jsonl` (timestamp, purpose, n_texts, dims, instruction, batch sha256; never raw user text). The README call table is generated from this ledger. No other file may talk to the API.
3. **Cache first.** Key = `sha256(model|dims|instruction|text)`. Never embed the same thing twice. Commit vectors and cache to the repo. The whole product must run from cache with zero network. API access is temporary and can disappear without warning.
4. **Secrets:** the key lives in `.env` (gitignored). Never commit, print, log, or ship it in frontend code.
5. **Language = Unicode script ranges only** (`lib/script.py`). No langdetect/fastText.
6. **Allowed libs:** numpy, scipy, scikit-learn, umap-learn, hdbscan, pandas, httpx/requests, beautifulsoup4/lxml/trafilatura, feedparser, fastapi/uvicorn, pydantic, rule-based transliteration (`indic-transliteration`). Web: Vite, TypeScript, d3, regl/three/pixi. `scripts/audit_models.py` greps for forbidden imports (openai, anthropic, transformers, sentence_transformers, torch, tensorflow, fasttext, langdetect, langid, googletrans, whisper, pytesseract, etc.). It must pass before every push.
7. **Never fabricate.** No invented sources, URLs, stats, quotes. No synthetic or translated text presented as a real forward. Anything constructed (sample chat, romanized slice, hard negatives) is labeled `constructed` in the data, the UI and the README.
8. **Eval integrity:** frozen dev/test split. Tune on dev only. Run test once per release. Publish unfavorable numbers.
9. **Data hygiene:** obey robots.txt and site terms, throttle requests, store only the fields in `DATA.md` (excerpt ≤300 chars + URL, never full articles), credit everything in `CREDITS.md`.
10. **User text privacy:** chat/paste text is processed per request and not persisted. Strip phone numbers, emails, names-before-colon in chat exports BEFORE any API call.
11. **Never say "safe".** The product says "no known warning matches", never "this is safe". Use "reported in" (news evidence), never "circulates in", unless a source says so.

## 2. Autonomous operating mode

- Do not ask for permission or wait for answers. Pick the default that best serves usefulness, India-fit, end-to-end working, result quality and clear explanation. Log it as one line in `docs/DECISIONS.md` and continue.
- **Blocked?** Append to `docs/BLOCKERS.md` (what, what you tried, what is needed). Switch to the next unblocked task immediately. Never idle.
- **Needs Anuj?** Append to `docs/HUMAN.md`, use a clearly marked provisional placeholder, keep going.
- Work `docs/TASKS.md` top to bottom within your lane. Tick boxes only when the task's "Done when" is met and verified by running it.
- When all boxes are ticked, run the **Polish loop** at the end of `TASKS.md`, repeatedly. Do not declare "finished" and stop while any box is open or the loop has not run.
- Prefer boring, deterministic, debuggable code. Fixed seeds everywhere. No notebooks as the source of truth.

## 3. Git cadence: keep pushing

- **Commit after every completed task or meaningful unit. Push after every commit.**
- **Never hold more than ~20 minutes of unpushed work.** Push before any long job (crawl, embed run, UMAP, build) and right after it.
- Message format: `lane: what`, e.g. `data: add RBI awareness items for 9 languages`.
- `git pull --rebase` before every push. Resolve conflicts by keeping both sides' intent. Never force-push `main`; never rewrite shared history.
- `main` must always run from cache. Experimental or broken work goes on a branch `agent/<lane>-<topic>` and merges when green.
- Do not commit raw HTML dumps or secrets. Vectors are OK as float16 `.npy` (use git LFS for files >50 MB).
- **Update `docs/STATUS.md` on every push** (≤15 lines: done / in progress / next / blockers).

## 4. Lanes and ownership (avoids merge conflicts)

| Lane | Owns | Reads |
|---|---|---|
| **A: Data** | `pipeline/fetch/`, `data/raw/` (gitignored), `data/processed/`, `CREDITS.md` | DATA.md |
| **B: Engine + Eval** | `pipeline/maun/`, `eval/`, `configs/`, `data/vectors/`, `data/ledger/` | ENGINE.md, EVAL.md |
| **C: Frontend** | `web/` | UI.md, `contracts/` |
| **D: Server + Docs** | `server/`, `README.md`, `scripts/`, deploy config | SPEC.md |

Single agent? Run lanes in order A→B→C→D but always take the next unblocked task and interleave.
Shared contracts (`contracts/*.schema.json`, `contracts/fixtures/`) change only with a `DECISIONS.md` entry and a note in `STATUS.md`. Lane C builds against fixtures until real data lands.

## 5. Quality bar

- Runs end-to-end from cache. Deterministic outputs.
- Every number shown in the UI comes from `web/public/data/eval.json`. Never hardcode a metric.
- Every README claim is backed by a number in `eval/` outputs.
- No lorem ipsum. Every UI state is designed: loading, empty, abstain, weak match, error, snapshot mode.
- Mobile first (390 px), then desktop. Keyboard focus visible. `prefers-reduced-motion` respected.

## 6. Don't

- Don't add features outside `SPEC.md` until the polish loop.
- Don't refactor for taste, add auth, accounts, or databases.
- Don't tune on the test split. Don't hide failures.
- Don't re-embed what the cache already has.
