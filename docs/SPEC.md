# SPEC: Maun

## 1. Thesis

Scams mutate across languages faster than official warnings do. A "digital arrest" script appears in Marathi and Odia, but the official debunk may exist only in Hindi or English. Maun uses Param 2's cross-lingual geometry to (a) match any forward to human-written warnings across 22 languages, and (b) map where warnings are missing.

**Anti-LLM pitch:** every output is a human-authored document with a similarity score and a source link. The system cannot hallucinate because it cannot write.

Judging criteria to optimize: usefulness, India-fit, works end to end, result quality, clarity of explanation. Judges are BharatGen model experts: show cross-lingual geometry, honest evals, and clean model-call accounting.

## 2. Users

- **Citizen** (mobile, WhatsApp-native): pastes a forward or drops a chat export, gets a warning or an honest "no known match".
- **Agency / fact-checker:** sees the warning-gap map: which scams are reported in which languages with no warning indexed, so they know where to publish next.

## 3. Views (details in `UI.md`)

| ID | View | Job |
|---|---|---|
| V0 | Night map (landing) | Languages lit where a warning exists; dark with static where a scam is reported but no warning is indexed |
| V1 | Language Collapse | Galaxy morphs from clusters-by-script to clusters-by-scam; live purity numbers |
| V2 | Check | Paste a forward → match, abstain, scam-type risk, sentence heatmap, evidence receipts |
| V3 | Chat scan | Drop a WhatsApp export → timeline of flagged forwards, grouped across languages |
| V4 | Lineage board | One scam's variants across languages and time, similarity deltas, "emerging" flag |
| V5 | Proof | Eval tables, ablations, API-call ledger, limitations, credits |

## 4. Engine features (details in `ENGINE.md`)

1. Script-level mean-centering (language-cone debiasing) with ablation.
2. Claim → warning match with calibrated abstention.
3. Exemplar-based scam-intent scoring (scam vs genuine-notice hard negatives), non-parametric.
4. Sentence-level manipulation heatmap.
5. Scam clustering, warning-gap matrix, lineage.
6. Chat export scan.
7. Optional, only if the API probe confirms support (`API_NOTES.md`): `instruction` conditioning for intent vs topic; Matryoshka dimension benchmark.

## 5. Claim policy (copy rules)

- Say "reported in {language}" for news evidence; "no warning in our index for {language}" for gaps. Never "scam circulates in X" without a source saying so.
- Abstain copy: "No known warning matches this. That does not mean it is safe."
- Static help footer: India cyber crime helpline **1930** and **cybercrime.gov.in**.
- Speaker counts come from `data/static/speakers.json` (Census 2011, cite it). The headline stat is labeled as an estimate with a tooltip explaining the index-based method.
- Map colors states by dominant language; state ≠ language. Say so in a note, and provide the language dock for languages without a state shape.

## 6. Repo layout

```
AGENTS.md  CLAUDE.md(symlink)  README.md  CREDITS.md  .env(gitignored)
docs/            SPEC DATA ENGINE EVAL UI TASKS API_NOTES STATUS DECISIONS BLOCKERS HUMAN
contracts/       *.schema.json  fixtures/
configs/         engine.yaml  tuned.yaml  features.yaml
data/raw/        (gitignored)  data/processed/  data/vectors/  data/ledger/  data/static/
pipeline/fetch/  pipeline/maun/  (embed, script, center, match, scam_score, sentences, cluster, gap, lineage, layout, chat)
eval/            run_all.py  tune.py  report.py
server/          app.py  (live mode + snapshot mode)
scripts/         audit_models.py  build_web_data.py  make_readme_tables.py
web/             Vite + TS app;  web/public/data/*.json
```

## 7. Data contracts (JSON schemas in `contracts/`; fixtures first)

**Taxonomy `scam_type`:** `digital_arrest, kyc_freeze, fake_govt_scheme, investment_task, electricity_disconnect, parcel_customs, job_task, lottery_prize, sextortion, upi_refund_qr, fake_customer_care, miracle_cure, loan_app, fake_challan_apk, aadhaar_pan_update, other`

**`corpus.json`**: array, row order = vector row order.
```
{ id, type: "warning"|"report"|"scam_exemplar"|"legit_exemplar",
  lang, script, text (≤300 chars), source, url, date|null,
  verdict: "false"|"misleading"|"true"|"advisory"|null,
  scam_type|null, pair_id|null,   // same advisory in different languages share pair_id
  split: "dev"|"test", constructed: bool, vec_idx }
```
**Vectors:** `data/vectors/{tag}.npy` (float16, L2-normalized) + `{tag}.meta.json` {model_id, dims, instruction, created, n}. Real-model output only; mock output must never land here.

**`clusters.json`**: `[{cluster_id, scam_type, medoid_id, member_ids, by_lang:{lang:{warnings,reports,exemplars}}}]`

**`gap_matrix.json`**: `{clusters:[cluster_id], languages:[lang], cells:[{cluster_id, lang, warnings, reports, status:"warned"|"gap"|"nodata"}], speakers:{lang:int}}`
Status rule: `warned` if warnings>0; `gap` if reports>0 and warnings==0; else `nodata`.

**`layout_raw.json`, `layout_centered.json`**: `{ids:[...], xy:[[x,y],...]}` in [-1,1], Procrustes-aligned to each other.

**`lineage.json`**: `[{cluster_id, nodes:[{id,date,lang}], edges:[{from,to,sim_delta}], emerging:[id]}]`

**`samples.json`** (snapshot mode, precomputed): `[{id, label, text, script, result:{status, matches:[{id,sim}], pair_versions:[id], scam_scores:{type:score}, sentences:[{text,start,end,score,type,advisory_id}], neighbors:[{id,sim}]}}]`

**`eval.json`**: all metrics from `EVAL.md`, keyed by task id (E1…E8).
**`ledger.json`**: summarized `api_calls.jsonl` (purpose, n_calls, n_texts, dims, instruction).
**`sample_chat.txt`**: constructed WhatsApp export, labeled as constructed.

## 8. Live mode vs snapshot mode

- **Live:** `server/app.py` `POST /api/check {text}` and `POST /api/chat {texts[]}` embed via `embed.py`, match against cached corpus vectors, return the shape of `samples.json[].result` plus `neighbors` (for placing a probe dot).
- **Snapshot:** if the API key is absent/dead or `SNAPSHOT_MODE=1`, the UI serves `samples.json` and shows a "Demo snapshot" badge. Free-text input shows a clear message that live embedding is off, and offers the sample chips instead.
- The static site (V0, V1, V4, V5, sample results) must work with no server at all.
- Probe dot placement: similarity-weighted average (k=5) of neighbor coordinates from `layout_centered.json`.

## 9. Success criteria

All of `TASKS.md` "Done gate" passes, and the README states every number from `eval/` outputs.
