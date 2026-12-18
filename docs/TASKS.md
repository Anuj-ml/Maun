# TASKS: ordered work list

Tick a box only when its **Done when** is verified by running it. Commit + push after each task (see `AGENTS.md` §3). Lane tags: **[A]** data, **[B]** engine/eval, **[C]** frontend, **[D]** server/docs.

## P0: Foundations (all lanes; do first)

- [x] **[D] Repo skeleton.** Layout from `SPEC.md` §6, `.gitignore` (`.env`, `data/raw/`), `CLAUDE.md` symlink to `AGENTS.md`, empty `STATUS/DECISIONS/BLOCKERS/HUMAN.md`, `Makefile` (`make all`, `make audit`, `make web`). Done when: fresh clone → `make audit` passes.
- [x] **[D] `scripts/audit_models.py` + pre-push hook.** Fails on forbidden imports/strings (`AGENTS.md` §1.6) in any tracked file outside `docs/`. Done when: a test file importing `torch` makes it fail.
- [x] **[B] API probe.** Read `docs/API_NOTES.md`. Call the API once with a tiny batch; record: endpoint/auth shape, max batch, rate limits, output dim, and whether `instruction` and `dimensions` work. Write facts into `API_NOTES.md` and `configs/features.yaml`. Done when: both feature flags are decided by observation, not assumption.
- [x] **[B] `embed.py` + cache + ledger + `script.py`** with unit tests. Done when: second identical call makes zero network requests and the ledger shows exactly one entry.
- [x] **[A] Contract fixtures.** `contracts/*.schema.json` + `contracts/fixtures/*` (≈30 items, 6 languages, mix of warned/gap/nodata). Done when: Lane C can render every view from fixtures.
- [x] **[A] Static data:** `speakers.json`, `lang_regions.json`, `lang_names.json`. Done when: all 22 scheduled languages + English present with sources noted.

## P1: Data (Lane A)

- [x] **Fetchers per source** in `pipeline/fetch/`, each with caching, throttling, robots check. Done when: each writes `data/processed/*.jsonl` matching the schema, with a per-source count in `COVERAGE.md`.
- [x] **Warnings + scam exemplars** from sources in `DATA.md` §2. Done when: minimum bars in `DATA.md` §5 are met or the shortfall is logged.
- [x] **Legit exemplars** (≥120, each with source). Done when: spot-check of 20 shows they are genuine official formats.
- [x] **`pair_id` linking** for sibling-language versions. Done when: ≥150 cross-lingual pairs, ≥40 on test.
- [x] **`scam_type_rules.yaml`** + labeling pass. Done when: every item has a `scam_type` (or `other`) from rules only.
- [x] **Reports:** RSS per language, ≥14 days. Done when: `COVERAGE.md` lists reports per language; missing languages marked `nodata`.
- [x] **Hard negatives** (3 kinds, `DATA.md` §4). Done when: counts meet the bars.
- [x] **Merge + freeze split.** `scripts/build_web_data.py` → `corpus.json`. Done when: split is hash-deterministic and committed; never changed afterwards without a `DECISIONS.md` entry.

## P2: Embedding (Lane B)

- [x] **Embed corpus** (purpose `corpus`/`exemplars`/`reports`), default setting. Done when: `data/vectors/raw_*.npy` + meta committed, row-aligned with `corpus.json`, ledger complete.
- [x] **Variants only if supported:** instruction-conditioned intent embeddings; Matryoshka dims. Done when: each variant is cached under its own key and meta.
- [x] **Romanized slice** (rule-based, constructed, labeled) embedded. Done when: `constructed:true` rows present and excluded from main metrics.

## P3: Engine (Lane B)

- [x] `center.py` (+ stats file). Done when: E4 purity@10 improves raw→centered, or the result is reported honestly if not.
- [x] `match.py` with thresholds from `tune.py`. Done when: dev run emits τ_hi/τ_lo to `tuned.yaml`; CLI `python -m maun.match "text"` returns top-5 + status.
- [x] `scam_score.py` (+ instruction variant if supported). Done when: AUROC reported vs centroid baseline.
- [x] `sentences.py`. Done when: handles Devanagari, Tamil, Urdu, Latin samples; unit-tested splitting.
- [x] `cluster.py` → `clusters.json`; `gap.py` → `gap_matrix.json`; `lineage.py` → `lineage.json`.
- [x] `layout.py` → `layout_raw.json`, `layout_centered.json` (Procrustes-aligned).
- [x] `chat.py` + parser tests + `sample_chat.txt` (constructed, disclosed).
- [x] **`samples.json`:** ≥12 samples across ≥8 scripts (real items from the test split where possible; label provenance), precomputed results for snapshot mode.

## P4: Evaluation (Lane B)

- [x] `eval/tune.py` (dev) → `tuned.yaml`. Done when: only dev data touched.
- [x] `eval/run_all.py` E1–E8 → `eval.json`, `EVAL_REPORT.md`, figures. Done when: test run executed once, with CIs and n; top-20 error analysis written.
- [x] Add `HUMAN.md` tasks for E5/E7 labels and a placeholder row in the report until Anuj fills them.

## P5: Frontend (Lane C)

- [x] **Study the supplied references + design plan** (`docs/refs/README.md`, `UI.md` §2–3). Open every image in `docs/refs/`, sample values, write `docs/refs/NOTES.md` (one line per image: sampled values, what was taken, what was rejected), then the token file. Done when: all 12+ images are covered in `NOTES.md` and each `UI.md` component maps to a reference.
- [x] **Reference components, built once and reused:** evidence sheet with file tabs, stamp and receipt slip (ref-10); filament neighbor view with similarity-as-focus (ref-03); leader-line callout and comet-tail glyph (ref-04); α arc scrubber (ref-12); language hex tile map (ref-08); torn-edge divider and grain (ref-02, ref-11); dither static texture (ref-11). Done when: each renders on fixtures in an isolated test page and was compared side-by-side with its reference image.
- [x] **App shell, routing, tokens, self-hosted fonts incl. all scripts.** Done when: every script in the corpus renders without tofu boxes.
- [x] **V0 Night map** on fixtures → real `gap_matrix.json`. Done when: picking a scam re-lights map and dock; reduced-motion variant works.
- [x] **Galaxy component** (WebGL) + **V1 Language Collapse**. Done when: morph is smooth at ~6k points; purity numbers read from `eval.json`.
- [x] **V2 Check** (all states: match, weak, abstain, error, snapshot, loading). Done when: every sample chip renders correctly offline; probe glide into galaxy works.
- [x] **V3 Chat scan** (Worker parse, drop zone, timeline, groups, sample chat). Done when: sample chat shows ≥3 groups across ≥3 languages.
- [x] **V4 Lineage board.** Done when: ≥1 cluster shows an "emerging" node with the right label.
- [x] **V5 Proof page** from `eval.json`, `ledger.json`, `COVERAGE.md`. Done when: no hardcoded numbers (grep check).
- [x] **Responsive + a11y pass** (390/768/1440, keyboard, contrast, hatch texture for gaps).

## P6: Server and deploy (Lane D)

- [x] **`server/app.py`**: `/api/check`, `/api/chat`, `/api/health`; key server-side only; per-IP rate limit; request-size cap; no request-text logging. Done when: with key → live result; without key → clean snapshot response.
- [x] **Snapshot-mode switch** (env + auto-detect on API failure). Done when: killing the key mid-session degrades to snapshot with the badge, no crashes.
- [x] **Deploy:** full-stack Vercel Services (Vite `web` + FastAPI `api`), URL `https://maun-xi.vercel.app/`. Done when: V0 loads (200, 0 console errors), `/api/health` reports `mode: live`, `/api/check` and `/api/chat` return live results. Verified 2026-12-18.

## P7: README and submission hygiene (Lane D, with B)

- [x] **README:** what it does (1 paragraph + screenshots/GIFs), how to run from cache, architecture diagram, **model-call table generated from the ledger**, evaluation summary (tables from `eval.json`), limitations, credits, rules compliance statement. Done when: every number traces to `eval/` output.
- [x] **`CREDITS.md` complete.** **`make audit` green.** **`make all` rebuilds from cache with identical outputs.**
- [x] **Submission bundle:** one repo link containing code, README with the call list, short evaluation, optional demo link. Done when: a fresh clone + `make all` + `make web` works with the network off.

## Polish loop (run repeatedly after all boxes are ticked)

1. Re-read `UI.md` §2 and screenshot every view at 390 and 1440 px; fix anything generic, cramped, or inconsistent.
2. Read `EVAL_REPORT.md` error analysis; fix the cheapest high-impact failure classes (without touching test tuning); rerun dev → single test run.
3. Click through the demo as a stranger: paste a Tamil forward, an abstain case, drop the sample chat, scrub the collapse, open a lineage. Fix every rough edge or confusing copy.
4. Audit README claims vs `eval.json`. Remove any claim without a number.
5. `make audit`, `make all`, push. Update `STATUS.md`. Repeat from 1 until a pass finds nothing worth fixing.

## Done gate (all must be true)

- [x] Only Param 2 calls exist; ledger covers every call; README table matches the ledger.
- [x] Runs end-to-end from cache, offline.
- [x] V0–V5 complete with all states designed; snapshot mode works.
- [x] Eval E1–E8 reported with n, CIs, failures; test run done once.
- [x] No fabricated or unlabeled constructed data; CREDITS complete.
- [x] `HUMAN.md` lists everything Anuj must verify, ordered by importance.
- [x] Last commit pushed; `STATUS.md` current.
