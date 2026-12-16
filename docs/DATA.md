# DATA: acquisition plan (Lane A)

Goal: a real, multilingual, source-credited corpus with ground truth that makes the evaluation trustworthy.

## 1. Item types

| type | what | role |
|---|---|---|
| `warning` | Official or verified debunk/advisory (excerpt of the claim + verdict + link) | Retrieval targets. Defines "warned" in the gap map |
| `scam_exemplar` | Text of an actual scam message/claim as quoted by a fact-check or advisory | Scam-intent exemplars, query set |
| `legit_exemplar` | Genuine official notices/templates (bank/UPI/government awareness showing real formats) | Hard negatives for intent scoring |
| `report` | News headline about a scam/fraud, per language | Circulation evidence ("reported in") |

A fact-check's claim text can serve as both `scam_exemplar` and the query; its verdict/explanation excerpt is the `warning`. Keep them as separate rows sharing `pair_id` conventions in section 4.

## 2. Sources (discover current URLs yourself; do not trust remembered paths)

**Warnings / exemplars:** PIB Fact Check and PIB regional-language releases; RBI awareness material (e.g. "RBI Kehta Hai", multi-language); I4C / Cyber Dost and cybercrime.gov.in advisories; CERT-In advisories; DoT Sanchar Saathi / Chakshu; TRAI consumer advisories; SEBI investor-awareness; NPCI/UPI awareness; state police cyber-cell advisories in regional languages; multi-language fact-checkers (Vishvas News, Newschecker, BOOM, Factly, Fact Crescendo, Alt News regional editions).
**Legit exemplars:** the same organisations' "how a genuine notice/SMS looks" pages, official sample notices, real bank/UPI alert formats published as awareness.
**Reports:** Google News RSS per language/edition (`hl={lang}&gl=IN&ceid=IN:{lang}`) plus 1–2 regional outlet RSS per language. Pull ALL general headlines, then let embeddings pick the scam-related ones (no translated keyword lists needed). Also pull crime/cyber/state sections where available.

**Coverage target:** attempt all 22 scheduled languages + English. Languages with no usable source are shown as `nodata` and greyed in the UI with the note "no public feed/advisory found". Never pad.

## 3. Collection rules

- Obey robots.txt and terms. If a site forbids scraping, use its RSS/API, or store link-only metadata. Throttle (≥1 s/request), identify with a polite User-Agent.
- Cache raw responses in `data/raw/` (gitignored). Commit only `data/processed/*.jsonl` with the schema fields: excerpt ≤300 chars (claim/headline/advisory gist), `url`, `source`, `date`, `lang`, `script`, `verdict`, `scam_type`, `pair_id`.
- Fix encoding: NFC-normalize, strip HTML, collapse whitespace, drop items <15 chars. Keep native script; do not transliterate real data.
- `lang` comes from the source's declared language (site edition/RSS lang), validated by `script.py` (script mismatch → flag, don't auto-fix).
- Dedupe exact and near-exact text per source.
- Credit every source in `CREDITS.md` (name, URL, what was taken, date accessed).

## 4. Ground truth for evaluation

- **`pair_id`:** assigned when the *same advisory/fact-check* exists in multiple languages (site language switcher, "also available in", official multi-language bulletin). These sibling versions are the cross-lingual positives. Prefer sources that publish sibling versions.
- **`scam_type`:** map each item to the taxonomy using source category/tags or a hand-written rules file `data/static/scam_type_rules.yaml` (visible, auditable, regex over the item's own text/tags). No model-assigned labels. Unmapped → `other`.
- **Hard negatives (must exist):** (1) genuine notices from the same orgs, (2) different scams with similar surface (digital arrest vs parcel/customs), (3) same scam, different facts (changed amount/date/authority).
- **Split:** deterministic hash of `pair_id` (or `id`) → 60% dev / 40% test. Frozen at first commit of `corpus`. Siblings stay in the same split.
- **Romanized slice (constructed):** rule-based transliteration of Devanagari items to Latin (`indic-transliteration`, documented scheme). Label `constructed:true`, report separately; this is not natural Hinglish. Any natural code-mixed text supplied by Anuj goes in `data/static/codemixed_human.jsonl` (see `HUMAN.md`).

## 5. Minimum bars (quality of evidence, not effort)

| Set | Minimum for the numbers to be credible |
|---|---|
| `warning` | ≥500 items across as many languages as sources allow; ≥10 languages with ≥10 items |
| Cross-lingual positive pairs (`pair_id` ≥2 languages) | ≥150 pairs, ≥40 on the test split |
| `scam_exemplar` | ≥300, spanning ≥10 scam types |
| `legit_exemplar` | ≥120, each with its source |
| `report` | ≥14 days of headlines for every language with a feed |
| Hard negatives | ≥60 labeled pairs on dev, ≥30 on test |

If a bar can't be met, record the shortfall in `DECISIONS.md` and state it in the README limitations.

## 6. Static files (Lane A)

- `data/static/speakers.json`: first-language speakers per scheduled language (Census 2011), with source note.
- `data/static/lang_regions.json`: language → states/UTs (dominant), plus languages with no single state.
- `data/static/scam_type_rules.yaml`, `data/static/lang_names.json` (English + native script names).
- `contracts/fixtures/*`: small hand-built fixtures (≈30 items, 6 languages, every state: warned/gap/nodata) for Lane C. Create these first.

## 7. Outputs

`data/processed/{warnings,scam_exemplars,legit_exemplars,reports}.jsonl` → merged by `scripts/build_web_data.py` into `corpus.json` (row order fixed, `vec_idx` assigned). Report counts per language × type in `data/processed/COVERAGE.md` (auto-generated; used verbatim in README).
