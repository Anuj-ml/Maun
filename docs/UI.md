# UI: design direction and views (Lane C)

Build against `contracts/fixtures/` first; swap in real data when it lands. Mobile first (390 px), then desktop (1440 px).

## 1. Concept: India at night

Think night-light satellite imagery. **Light = warning exists. Darkness with static = scam reported, no warning indexed.** Colour is data, not decoration. One memorable thing: the night map re-lighting when you pick a scam. Everything else stays quiet.

## 2. Design plan (tokens)

**Colour (named; keep semantic):** Anuj overrode the dark reference palette on 2026-12-18: the product is light-first. Dark refs supply composition and parts (hairlines, torn edge, file tabs, dither, arcs), not the ground colour.
- Page `#F6F3EC` · Surface `#FFFDF8` · Surface alt `#EFEAE0` · Rule `rgba(28,37,52,0.16)`
- Warned `#9A5A12` (text/stroke) with fill `#F2D9A4` and core `#FFE6AD` — light = warning indexed
- Gap / risk `#B23A46` with fill `#F4DEDB` + dither (used only for gaps and risk) · No data `#E6E9ED`
- Ink `#1C2534` · Muted `#5E6875` · Cobalt `#3B5BA8` (small evidence-desk accent only)

**Palette status:** final light values are logged in `docs/refs/NOTES.md` and `DECISIONS.md`. Keep the semantics: warmth = warning exists, dithered rust = reported with no warning, flat grey = no data.

**Type (from the references):** display serif = a light, high-contrast serif for statuses and big numerals (ref-10, ref-12); chapter titles = a condensed bold grotesque (ref-04); annotations = italic serif (ref-04, ref-10); body = Newsreader or equivalent readable serif/sans, generous line-height; Indic = Noto Serif / Noto Sans per script, **self-hosted subsets** for all scripts present in the corpus (Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam, Arabic/Urdu, Ol Chiki, Meetei Mayek). Tabular numerals for data. Sentence case everywhere. Line length <70 characters.

**Layout:** full-bleed night map as hero; narrative scroll in chapters with a sticky visual; left-aligned text; Check is a bottom sheet on mobile and a right rail on desktop.

**Principles:** (1) light/dark always means the same thing; (2) show evidence (neighbors, scores, sources) in every result; (3) abstaining is a first-class, well-designed state; (4) one orchestrated motion per view.

**Generic traps to avoid:** cream + terracotta; near-black + single acid accent; identical rounded cards with soft grey shadows; gradient wash decoration; tracked-out ALL-CAPS eyebrows above headings; mono type for every label; "→" on every link; numbered 01/02/03 markers on non-sequential content; accenting one word of a headline; fade-up on every section. Mix card radii by hierarchy; Paper panels look like evidence sheets, not SaaS cards.

## 3. References (supplied by Anuj; mandatory)

The images in `docs/refs/` (`ref-01` … `ref-12`, plus `ref-13`/`ref-14` if present) are the visual source of truth. **Open and look at every image before designing, and again before building each component.** `docs/refs/README.md` maps each image to the *piece* to take (they are parts, not screens). Sample real values from the images (colours, line weights, glow falloff, type contrast) and record them in `docs/refs/NOTES.md`.

Component map, in short:

| Piece | From | Used in |
|---|---|---|
| Night glow, navy + gold, hairline borders | ref-01 | V0, V1 |
| Grain, hairline frames, torn-edge section divider, dotted arcs with end dots | ref-02 | all; transition from night to Paper |
| Query node with curved filaments; similarity as focus/blur | ref-03 | V2 evidence receipts, probe |
| Leader-line callouts, tapered ribbons, comet-tail glyphs, bubble matrix | ref-04 | V1, V4, V5 |
| Dot-matrix map, tick scrubber | ref-05 | V0 map option, V4 time |
| Region select with lettered handles, linked views | ref-06 | V1 ↔ V0 |
| Equal-area hex cluster map | ref-07 | V0 tile option |
| Language tile map (one hex per language, rough geography) | ref-08 | V0 language dock |
| Anchor with strings and pins, annotation slips | ref-09 | V4 |
| Paper sheets, file tabs per language, stamps, excerpt sheets, receipt slip | ref-10 | V2, V3, V4 cards |
| Stacked folder tabs, paper grain, dithered static | ref-11 | navigation, gap texture |
| Dotted-arc scrubber, light serif numerals | ref-12 | V1 α scrubber, V4 time, V5 look |

Rules: recreate effects in code; never ship the reference images or their stock photos. A reference element that is decorative (all-caps tags, `01–04`, code labels) is skipped unless it carries information.

## 4. Views

### V0: Night map (landing)
```
┌────────────────────────────────────────────┐
│ Scams speak every Indian language.         │
│ Warnings don't.                            │
│        [ India at night, lit by language ] │
│ rail: ◉digital arrest  ○kyc  ○parcel …     │
│ "≈ 31 crore speakers live where this scam  │
│  is reported but no warning is indexed."   │
│ language dock (tiles incl. no-state langs) │
└────────────────────────────────────────────┘
```
- State polygons (TopoJSON, simplified) glow Lamp if the state's dominant language is `warned` for the selected scam; Static pulse (slow, low amplitude) if `gap`; flat Harbor if `nodata`. Hover/tap → language names, warning count, report count, link to evidence.
- Picking a scam re-lights the map (≈600 ms eased transition; the view's one orchestrated moment).
- Language dock (ref-08): a **tile map, one hex per language** (22 + English) placed in rough geographic position, with the same three states by luminance/texture. Language family shown subtly (border tint), verified from a public source. Konkani, Bodo, Santali etc. are visible even without a state shape.
- Map rendering (ref-01, ref-05): additive-glow points with a bright core and wide faint halo, optionally as a dot-matrix India; hairline borders; labels only on hover/selection. Optional toggle to the equal-area hex-cluster version (ref-07).
- Gap texture (ref-11): dithered pixel static, animated very slowly; it is also the non-colour cue for accessibility.
- Section transition from this night world into Paper sections uses the torn-paper edge (ref-02).
- Note under map: "States are coloured by dominant language. Many states speak several."
- Headline stat from `gap_matrix.json` (sum of speakers over gap languages), tooltip explains the index-based method and Census 2011 source. If a cluster has no gaps, say so plainly.

### V1: Language Collapse
- Sticky WebGL/Canvas galaxy (all corpus points, ~5–6k; do not use SVG).
- Chapter A: raw layout, colour by script. Text: "Same scam, different script, different corner of the map."
- Chapter B: the **α scrubber (ref-12)**, a dotted arc with nodes at α = 0, .25, .5, .75, 1 and the active value shown as a large serif numeral, drives the morph raw → centered (interpolate coordinates, eased); point colour cross-fades script → scam type. Live numbers from `eval.json`: language purity@10 raw → centered, shown as a **comet-tail glyph** (ref-04).
- Callouts use **elbow leader lines ending in a dot** with an italic serif name and a big number (ref-04).
- **Region select (ref-06):** drag a box with lettered corner handles; selected items list at the side and light up their languages on the night map (linked view).
- Hover: item text, language, source, `pair_id` siblings highlighted with thin dotted arcs (ref-02).
- This view also hosts the probe dot from V2 (see below).

### V2: Check
```
┌─ paste a forward (any language) ───────────┐
│ [ text area, Indic IME friendly ]  [Check] │
│ samples: हिंदी · தமிழ் · বাংলা · ଓଡ଼ିଆ · …    │
├────────────────────────────────────────────┤
│ status: Match / Weak match / No known match│
│ Paper card: advisory excerpt, source, date │
│  similarity bar with τ_lo / τ_hi ticks     │
│  also warned in: [hi][en][mr] chips        │
│ Why we think so: 3 neighbors from other    │
│  scripts with similarity                   │
│ Pattern signals: top-3 scam types + scores │
│ Message with highlighted sentences         │
└────────────────────────────────────────────┘
```
- **Result as an evidence sheet (ref-10):** the matched advisory is a Paper sheet with punched holes on a cobalt/dark desk. The status is an **italic serif word with a stamp**: *Matched*, *Possibly related*, *No known match*. **Other-language versions are file tabs on the sheet's right edge**, one per language; the tab for the user's script is raised. The neighbors ("why we think so") sit on an **overlapping excerpt sheet**; similarity and the τ ticks sit on a **torn receipt slip**. Corner metadata shows source, date, `pair_id`.
- **Neighbors as filaments (ref-03):** in "Why we think so", the query is the centre node, neighbors are small text cards joined by curved filaments; **similarity sets focus and opacity** (far = dim and softly blurred, near = sharp), with the similarity value as a tiny label.
- **Abstain:** neutral Fog/Paper state (stamp *No known match*): "No known warning matches this. That does not mean it is safe." plus 1930 / cybercrime.gov.in and a "report this" link to cybercrime.gov.in. Never red-alarm on abstain. **Weak:** same sheet, muted, "Possibly related".
- Risk uses Static only when the intent score crosses its threshold. Show scores as numbers, not just colour.
- Sentence highlights: underline/background in Static at varying opacity by score; tap a sentence → nearest advisory and type.
- Readable-version rule: show the advisory in the user's script if present; else the hi/en version plus the language chips.
- "Show on the map" places a probe dot into V1's galaxy (animated glide to its position, neighbors lit).
- Snapshot mode: badge "Demo snapshot"; free text disabled with explanation; sample chips remain fully functional.

### V3: Chat scan
- Drop zone for `.txt`. Parse locally in a Worker; only candidate texts (PII-stripped) go to the API. Privacy line above the drop zone: "Messages are checked, not stored."
- Timeline strip: one row per day, one bead per flagged message (size = similarity, colour = type). Unflagged messages are faint ticks, not hidden.
- Group chips: "Forwarded 7× in 4 languages". Click a bead → Paper detail panel identical to V2's result.
- Sample: "Try with a sample chat (constructed)" loads `sample_chat.txt`.

### V4: Lineage board
- Pick a cluster. **Anchor-and-strings (ref-09):** the earliest or best-known variant is the anchor; **taut Static strings** run to each variant with a pin dot at each card corner and the similarity delta as the label. Variants are small Paper sheets (ref-10) with language, date and an excerpt. Short **annotation slips** carry human-authored notes; the "emerging" variant gets a quiet pulse and the slip "Same scam, no matching warning yet".
- Optional ribbon mode (ref-04): tapered ribbons fan the source variant out into target languages, width = number of variants.
- Time scrubber with ticks along the bottom (ref-05 / ref-12). Pan/zoom. Keep it legible with ≤40 nodes by default; collapse the rest.

### V5: Proof (the "Paper world")
- A light editorial page (ref-12 surface and serif numerals; highlights in deepened Lamp amber, not terracotta) so evidence reads differently from the night map. Chapter titles in the condensed bold grotesque, annotations in italic serif with elbow leader lines (ref-04).
- Charts straight from `eval.json`: Recall@k matrix heatmap, abstention coverage curve, AUROC bars, and purity/Recall raw→centered as **comet-tail glyphs**; bubble matrix of language × scam type (size = reports, intensity = warnings). Also the API-call ledger, corpus coverage by language × type, limitations, credits. Write for expert readers; plain language, no hype.

### Navigation (ref-11)
- Desktop: **stacked folder tabs** for V0–V5, labelled by name (Map, Collapse, Check, Chat, Lineage, Proof). Mobile: a bottom bar with the same six names. Paper grain on Paper panels.

## 5. Interaction and motion

- Motion that answers an action is welcome (re-light, morph, probe glide). Ambient motion: only the slow Static pulse on gaps. Nothing else animates on its own.
- Respect `prefers-reduced-motion`: swap morphs for cross-fades, stop pulses.
- Keyboard: every control reachable, visible focus ring in Lamp, ≥44 px touch targets.
- Contrast ≥4.5:1 for text; do not rely on colour alone (gap also gets a texture/hatch + label).

## 6. Copy rules

Plain verbs, sentence case, active voice, one job per element. Name things the user understands ("warning", "forward", "no known match"), not system terms ("embedding", "cosine") outside V5. Errors say what happened and how to fix it; no apologies. Empty states invite an action (sample chips). Optional Hindi strings go in `web/src/i18n/hi.json` and are flagged for human review in `HUMAN.md`.

## 7. Performance and delivery

- Static build (Vite). JSON gzip; lazy-load galaxy and map data; first paint of V0 uses a simplified map and the fixture-sized matrix.
- Galaxy: WebGL points with spatial hit-testing; target smooth 60 fps on a mid-range phone.
- No analytics, no third-party requests at runtime (fonts and map self-hosted).

## 8. Critique loop (every UI task)

After building a view: screenshot at 390 and 1440 px, compare against §2, fix. Then apply the mirror test: remove one decorative element. Record decisions in `docs/DECISIONS.md`.
