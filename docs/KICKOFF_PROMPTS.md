# KICKOFF: setup and prompts

## Setup (Anuj, once)

1. Create a GitHub repo `maun`. Copy this folder's contents in (`AGENTS.md` at the root, the rest in `docs/`). Push.
2. Fill the `TODO` fields in `docs/API_NOTES.md` from your API email. Put the key in `.env` as `PARAM2_API_KEY=...` (never committed).
3. Give every agent push access to the repo. Start one agent per lane (or one agent for all lanes).
4. Optional: ask the BharatGen Doubt portal whether LLM-assisted *authoring of eval data* is allowed. The docs avoid it, so this is only a confirmation.

## Prompts (paste one per agent)

**Lane A: Data**
> You are Lane A (Data) on the Maun project. Read `AGENTS.md`, then `docs/SPEC.md`, `docs/DATA.md`, `docs/TASKS.md`. Work P0 then P1 in order. Commit and push after every task and at least every 20 minutes; update `docs/STATUS.md` each push. Do not ask me questions; log blockers in `docs/BLOCKERS.md` and items for me in `docs/HUMAN.md`, then continue. Never fabricate data or sources. When your tasks are done, run the Polish loop for data quality and keep going.

**Lane B: Engine + Eval**
> You are Lane B (Engine + Eval) on the Maun project. Read `AGENTS.md`, then `docs/SPEC.md`, `docs/ENGINE.md`, `docs/EVAL.md`, `docs/API_NOTES.md`, `docs/TASKS.md`. Start with the API probe and `embed.py` (the only model gateway). Param 2 Embedding is the only AI model allowed anywhere. Work P0 → P2 → P3 → P4. Commit and push after every task and at least every 20 minutes; update `docs/STATUS.md` each push. Never tune on the test split. Do not ask me questions; log blockers and continue.

**Lane C: Frontend**
> You are Lane C (Frontend) on the Maun project. Read `AGENTS.md`, `docs/SPEC.md`, `docs/UI.md`, `docs/TASKS.md`. Do the reference hunt and design plan first, then build V0–V5 against `contracts/fixtures/`, swapping in real data as it lands. Take the design seriously: avoid the generic traps listed in `UI.md` §2. Screenshot and critique every view at 390 and 1440 px. Commit and push after every task and at least every 20 minutes; update `docs/STATUS.md` each push. Do not ask me questions; log blockers and continue.

**Lane D: Server + Docs**
> You are Lane D (Server + Docs) on the Maun project. Read `AGENTS.md`, `docs/SPEC.md`, `docs/TASKS.md`. Start with the repo skeleton and `scripts/audit_models.py` (and the pre-push hook), then the server with snapshot mode, deploy, and finally the README generated from `eval.json` and the API-call ledger. Commit and push after every task and at least every 20 minutes; update `docs/STATUS.md` each push. Do not ask me questions; log blockers and continue.

**Single agent (all lanes)**
> You own the whole Maun project. Read `AGENTS.md` first and follow it exactly. Work `docs/TASKS.md` top to bottom, interleaving lanes whenever one is blocked. Commit and push after every task and at least every 20 minutes. Do not ask me questions; use defaults, log decisions, blockers and human items in the docs, and keep going until the Done gate passes and the Polish loop finds nothing left to fix.

## Your end-of-run checklist (Anuj)

1. Read `docs/HUMAN.md`: do the verification items in order (eval labels, gap-map audit, code-mixed samples, Hindi strings).
2. Read `docs/EVAL_REPORT.md` and `README.md`; confirm every number and every claim.
3. Run `make audit && make all`, open the deployed URL on your phone, and click through V0–V5.
4. Confirm the call table in the README matches `data/ledger/api_calls.jsonl`.
5. Submit the one repo link as team leader.
