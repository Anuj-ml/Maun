# Reference Sampling Notes (`docs/refs/NOTES.md`)

All 12 images in `docs/refs/` visually inspected and pixel-sampled (`2026-12-17`).

| Ref | Sampled values (ground / surface / accents / ratios) | Taken | Rejected |
|---|---|---|---|
| `ref-01` | Deep navy `#080E22`–`#0D1430`, harbor `#182848`, gold core `#FFE29A`, warm halo `#F4C77B` (`avg #B6A176`), border hairline `1px rgba(255,255,255,0.14)`, glow radius ~4× core | Warm night-navy ground, additive gold glow points with tight bright core + soft wide halo, faint border hairlines, small white hover labels | Satellite terrain/relief photo |
| `ref-02` | Ground `#101014`, panel `#18181D`, border `1px #2E2E36`, dot-arc gold `#C2905A`, paper torn edge `#E8E8EC`->`#18181D` | Subtle dark noise grain, hairline-bordered panels, tiny square brand glyph (`8×8`), active-tab underline, torn-paper divider between dark and paper worlds, dotted arcs with terminal dots | Stock photos, orange arrow CTA, decorative `01–04` numbers |
| `ref-03` | Void `#08080A`, rim vignette `#180808`, filament `#D8D8D8` (`0.5–1px`), active outline `#E0457B` (`1.5px`), coordinate-style mini labels (`10px`) | Centre query node with curved cubic-bezier filaments, similarity encoded as CSS blur (`0–3px`) + opacity (`0.35–1.0`), Static outline on selected neighbor | Photo thumbnails, heavy global vignette blur |
| `ref-04` | Charcoal `#181818`, cream/copper gradient `#F4EDE0`–`#9E6651`, highlight alarm `#D14836`/`#E0457B`, 1px elbow leader line + `4px` dot, display/body contrast `~3.2×` | Condensed bold sans chapter titles + italic serif callouts with elbow leader lines + big tabular numeral, comet-tail glyphs (circle + gradient trail), bubble matrix (size vs intensity) | Non-Maun domain copy |
| `ref-05` | Deep slate `#081018`–`#182828`, muted steel `#8699A9`, graded square legend (`8×8`), 1px tick track | Dot-matrix India option (ordered dots inside states), compact stat blocks, bottom tick time scrubber | Crowded HUD sidebars, globe backdrop |
| `ref-06` | Slate `#181828`, selection frame `1px #98B8D8`, circular corner handles (`A`/`B`/`C`/`D`, `16px`) | Drag-select rectangle with lettered corner handles `A–D`, linked selection list + night-map highlight | Rainbow cluster palette (replaced with colorblind-safe script/scam tokens) |
| `ref-07` | Soft hex stroke `1px`, bold state abbreviations (`10–11px`), equal-area hex clusters | Optional equal-area India state hex-cluster cartogram toggle | Pastel mint ground |
| `ref-08` | Ordered hex grid (`32px` hexes), 4 luminance steps (`#E8E8E8`->`#68A858`), grouped legend | Language dock: 23 hex tiles (22 scheduled + English) in rough Indian geography; luminance = `warned`/`gap`/`nodata`, subtle border tint = language family | Multi-hue region palette, `?` decoration |
| `ref-09` | Cork `#C8B8A8`, dark ink `#181818`, taut string `#E0457B` (`1.5px`), pin dot `5px`, sticky note `#E8D8C8` | Anchor card + taut Static strings + corner pins + similarity-delta labels + Paper variant cards + annotation slips | Photoreal cork, photos, messy overlap |
| `ref-10` | Desk `#121216`, cobalt `#1848D8`, Paper `#F3EBDD`, excerpt pink `#E898A8`, receipt yellow `#F5E28C`, ink `#1A1A22`, serif display `~44px` (`3.1×` body) | Cobalt evidence desk, Paper sheet with punched holes, right-edge saturated language file tabs (active tab raised), italic serif status stamp, overlapping excerpt sheet, torn receipt slip with similarity + τ ticks, corner metadata | Fake lorem mono tags |
| `ref-11` | Warm craft `#988878`–`#181818`, paper grain opacity `0.05`, notched folder tabs, crisp 1-bit pixel dither `#181818`/`#989898` | Desktop stacked folder tab navigation (V0–V5), subtle paper grain on Paper sheets, dithered pixel static texture for `gap` accessibility | Khaki palette, decorative barcodes & `CODE_00x //` labels |
| `ref-12` | Editorial paper `#F4F2EA`, ink `#1C1C22`, active accent `#C97A2B` (deepened amber), dotted arc (`1px dashed`), light serif numerals `~42px` | Dotted arc α scrubber (`0, .25, .5, .75, 1`) with enlarged active serif numeral, V5 Proof light editorial Paper world with deepened amber highlights | Decorative scene illustrations |

## User override (2026-12-18): light-first product

Anuj rejected the dark-theme ground. Dark refs stay the source for **parts and composition** (ref-02 frames/torn edge, ref-03 filaments, ref-04 leader lines, ref-08 hex dock, ref-09 strings, ref-10 sheets/tabs/stamps, ref-11 dither, ref-12 arc). Ground colours above are **not** used. Sampled light replacement: page `#F6F3EC` and surface `#FFFDF8` (ref-12 editorial paper, ref-07/08 pale grounds), ink `#1C2534`, muted `#5E6875`, warned `#9A5A12` with fill `#F2D9A4` + core `#FFE6AD` (ref-12 deepened amber), gap/risk `#B23A46` with fill `#F4DEDB` + 1-bit dither (ref-04 alarm red, darkened for ≥4.5:1 on paper), no data `#E6E9ED`, cobalt accent `#3B5BA8` kept only behind evidence sheets (ref-10). Semantics unchanged: warmth = warning, dither = gap, flat grey = no data.

## Derived Maun Token Mapping (dark refs; historical, not shipped)
- `--bg-midnight: #0A1026` (ref-01 deep navy, no pure black)
- `--bg-harbor: #152142` (ref-01/06 secondary night surface)
- `--accent-lamp: #F4C77B` / `--accent-lamp-core: #FFE8B3` (ref-01 warm gold)
- `--accent-static: #E0457B` (gaps & risk ONLY — ref-03/09/10 alarm hue)
- `--text-fog: #94A3C4` (≥4.5:1 contrast on Midnight & Harbor)
- `--surface-paper: #F3EBDD` · `--surface-proof: #F5F2E9` · `--surface-excerpt: #EED5DC` · `--surface-receipt: #F4E49C` · `--surface-cobalt: #1848D8` · `--ink: #191B22` (ref-10/12)
- `--accent-amber-deep: #B8681C` (ref-12 V5 Paper-world highlight, ≥4.5:1 contrast on Paper)
