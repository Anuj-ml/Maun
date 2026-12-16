# CREDITS: Data, Static Resources, Fonts & Tools

Every source in Maun is credited below with URL, what was used, and access date (`2026-12-17`).

## Model
- **BharatGen Param 2 Embedding 1B (`bharatgenai/Param2-Embedding-1.4B`)** — https://huggingface.co/bharatgenai/Param2-Embedding-1.4B — Sole AI model used in Maun (Apache 2.0).

## Static Demographic & Linguistic Data
- **Census of India 2011, Statement 1 / Table C-16** — https://censusindia.gov.in/ — Mother tongue speaker counts for the 22 Scheduled Languages and English (`data/static/speakers.json`).

## Warnings & Scam Claims (Multilingual Fact-Checkers & Official Advisories)
- **Fact Crescendo** — https://factcrescendo.com/ (Hindi, English, Marathi, Tamil, Malayalam, Gujarati, Odia, Assamese, Bengali, Manipuri) — Excerpts (<=300 chars) + verdict + source URLs via public WP REST API, accessed `2026-12-17`.
- **Newschecker** — https://newschecker.in/ (English, Hindi, Marathi, Tamil, Gujarati, Punjabi, Bengali, Urdu) — Excerpts, `claimReviewed` claim texts, and source URLs via public WP REST API, accessed `2026-12-17`.
- **Vishvas News** — https://www.vishvasnews.com/ (Hindi, English, Bengali, Marathi, Tamil, Telugu, Gujarati, Punjabi, Urdu, Odia, Assamese, Malayalam) — RSS excerpts and source URLs, accessed `2026-12-17`.
- **Factly** — https://factly.in/ (English, Telugu) — Excerpts and source URLs via public WP REST API, accessed `2026-12-17`.
- **CERT-In (Indian Computer Emergency Response Team)** — https://www.cert-in.org.in/ — Public advisory and vulnerability note titles/links, accessed `2026-12-17`.
- **DoT Sanchar Saathi / Chakshu** — https://sancharsaathi.gov.in/ — Citizen awareness and suspected-fraud reporting notices, accessed `2026-12-17`.

## Legitimate Official Notices (`legit_exemplar`)
- **Reserve Bank of India (RBI)** — https://www.rbi.org.in/ — Official Press Releases RSS, Notifications RSS, and official RBI FAQs (currency, NBFC, payment systems, CIMS, Retail Direct), accessed `2026-12-17`.
- **CERT-In & DoT Sanchar Saathi** — Official regulatory and citizen-service notices, accessed `2026-12-17`.

## Regional Circulation Reports (`report`)
- **Google News India RSS** — https://news.google.com/rss (Hindi, Bengali, Marathi, Telugu, Tamil, Gujarati, Malayalam, Punjabi, Kannada, English) — Headlines + links, accessed `2026-12-17`.
- **BBC News Indian Languages RSS** — https://feeds.bbci.co.uk/ (Hindi, Tamil, Telugu, Bengali, Marathi, Gujarati, Punjabi, Urdu, Nepali) — Headlines + links, accessed `2026-12-17`.
- **OneIndia Kannada RSS** — https://kannada.oneindia.com/ — Headlines + links, accessed `2026-12-17`.
- **Dharitri (Odia)** — https://dharitri.com/ — Headlines + links, accessed `2026-12-17`.

## Tooling & Libraries
- Python scientific/web stack: `numpy`, `scipy`, `scikit-learn`, `umap-learn`, `hdbscan`, `pandas`, `httpx`, `beautifulsoup4`, `lxml`, `feedparser`, `fastapi`, `uvicorn`, `pydantic`, `indic-transliteration`.
- Frontend stack: Vite, TypeScript, D3.js, self-hosted Noto & editorial fonts.
