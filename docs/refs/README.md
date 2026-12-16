# refs/: visual reference map (Lane C)

The 12 images in this folder are Anuj's picks. **They are the source of truth for look and feel; this file is only a guide.** Where this text and an image disagree, the image wins.

## How to use these (read before designing)

1. **View every image yourself** (open the files; do not work from this text alone) before writing any UI code. Re-open the relevant image(s) before building each component and again when critiquing it.
2. **Each image is a *piece*, not a screen.** Never reproduce a layout wholesale. Extract the one or two ideas listed below, rebuild them in Maun's own system (`UI.md` §2), and combine them.
3. **Sample values from the images instead of guessing:** colours (pick pixels), type feel (weight, width, contrast, size ratios), line widths, glow falloff, spacing rhythm. Record what you sampled in `docs/refs/NOTES.md` (one line per image: sampled values + what you took + what you rejected).
4. Don't ship the reference images (or stock photos or text from them) in the product. Recreate effects in code (canvas/WebGL/SVG/CSS). The only assets allowed are ones you generate or have a clear licence for (credit in `CREDITS.md`).
5. Where a reference conflicts with a `UI.md` generic-trap rule (e.g. tiny ALL-CAPS tags, 01–04 numbering), the reference wins **only if the element carries information** (a type tag, a real sequence). Otherwise skip it.
6. Slots `ref-13` and `ref-14` are reserved for two further pins Anuj saved. If files with those names exist, treat them like the rest. If not, ignore.

## Image-by-image

### ref-01: India night lights → **V0 night map: atmosphere and glow**
- **Take:** deep navy base with no pure black; warm gold light points with soft falloff and a tight bright core; light clusters along roads and cities, dark voids elsewhere; faint thin white-ish outlines of borders; small clean white labels placed right next to bright points.
- **Build as:** additive-blend glow points (Canvas/WebGL) per language region, not a photo. Bright core + wide faint halo. Borders as hairlines at low opacity. Labels in the body sans, small, only for hovered/selected items.
- **Skip:** the satellite terrain/relief imagery.

### ref-02: Dark editorial panels → **frame language, section dividers, route arcs**
- **Take:** subtle grain/noise over dark; hairline-bordered panels; one tiny square glyph as a repeated brand mark; header with a thin underline on the active tab; the **torn-paper edge** between sections; map with **dotted arcs ending in small bright dots**; a small type tag on each card (only because it carries information: Warning / Report / Exemplar).
- **Build as:** the torn edge is the transition from the night world (V0/V1) to Paper "evidence" sections (V2–V5). Dotted arcs connect same-advisory versions across language tiles and neighbors across scripts. A tiny square glyph = Maun's mark.
- **Skip:** stock photography; the orange CTA button with arrow; numbering 01–04 (not a sequence for us).

### ref-03: Radial neighbor cloud → **V2 evidence receipts and probe**
- **Take:** one bright centre node with **curved filaments radiating to neighbors**; each neighbor carries a tiny coordinate-style label; **depth-of-field: far items blurred/dim, near items sharp**; a thin red outline marks the active item.
- **Build as:** the user's query is the centre; neighbors are small text cards; **focus/blur and opacity encode similarity**; labels show the similarity value (and script). Filaments are curved SVG/canvas lines. Selected neighbor gets a Static outline.
- **Skip:** thumbnails of photos; the heavy overall blur.

### ref-04: Flow ribbons and annotations → **V1/V4/V5 charts and callouts (strongest chart reference)**
- **Take:** muted charcoal ground; ribbons with **warm cream→copper gradients and a single rust-red stream as the highlight**; **annotation system:** italic serif label + a big percentage, joined by an **elbow leader line ending in a dot**; condensed bold sans for chapter titles against light italic serif for annotation names; **comet-tail glyphs** (a dot with a gradient trail showing change between two states); bubble matrix where **size and intensity are separate encodings**.
- **Build as:**
  - Leader-line callouts for the galaxy (V1) and for the proof charts (V5).
  - Tapered ribbons for lineage flows (V4): a source variant fans into target languages.
  - Comet-tail glyphs for before→after: language purity raw→centered, or Recall raw→centered per script.
  - A bubble matrix (language × scam type: size = reports, intensity = warnings) as an alternative view of the gap matrix in V5.
- **Principle to keep:** only one thing is alarm-coloured at a time; everything else stays muted.

### ref-05: Dot-matrix map HUD → **V0 map rendering option, time scrubber, stat blocks**
- **Take:** a map built from **small dots/columns** where brightness or height carries the value; legend as small graded squares; compact stat blocks with small delta chips; a **bottom time scrubber with ticks**.
- **Build as:** render the night map as a dot-matrix India (ordered dots inside state polygons) in addition to or instead of smooth polygons. Glow = warned; hatched/dither static = gap. Scrubber with ticks drives lineage time (V4) and the story of a scam over days.
- **Skip:** HUD density; the globe backdrop; the busy right column.

### ref-06: Linked map + 3D point cloud → **galaxy selection tool and linked views**
- **Take:** a **selection box with lettered corner handles (A/B/C/D)**; the same points shown in a flat map view and a 3D/tilted view at once; clusters coloured along a continuous spectrum.
- **Build as:** drag-select a region in the V1 galaxy with corner handles; the selected cluster's items appear in a side list and light up the matching languages on the night map (linked views). Optional tilt/3D of the galaxy.
- **Skip:** the rainbow colouring (use Maun's tokens; script colours must be distinguishable and colour-blind safe).

### ref-07: Hex tile cartogram (US) → **equal-area India tile map**
- **Take:** each state is a **cluster of small hexes (count ∝ size/weight)**, thin gaps, bold abbreviations inside.
- **Build as:** an optional "tile" version of the night map where each state/UT is a hex cluster sized by speakers or equal units, so Delhi and Goa are visible next to Uttar Pradesh. Pairs with ref-08 for the language dock.
- **Skip:** pastel rainbow on mint.

### ref-08: World hex tile map → **language dock (V0)**
- **Take:** **one hex per entity, arranged to preserve rough geography**; shade steps within a hue family; abbreviations inside; grouped legend.
- **Build as:** the language dock is a **tile map of the 22 languages + English**, one hex each, placed in rough geographic position (north: Kashmiri, Dogri, Punjabi; east/northeast: Bengali, Assamese, Bodo, Manipuri; and so on). **Luminance encodes warned/gap/nodata (the product's semantics); language family is encoded subtly** (border tint or small marker). Verify family classification from a public source before shipping.
- **Skip:** the full colour-by-region palette and the question-mark decoration.

### ref-09: Evidence board with red strings → **V4 lineage metaphor**
- **Take:** a **central anchor** with taut **strings radiating to items**; pins at string ends; mixed paper notes; small annotation slips.
- **Build as:** the lineage board in Maun's dark system: anchor = the earliest/best-known variant; strings = Static curves labelled with similarity delta; pins = small dots at card corners; annotation slips = short human-authored notes such as "same scam, no matching warning yet". Cards are Paper sheets (ref-10).
- **Skip:** photoreal cork, photos, clutter; keep it flat and precise.

### ref-10: Files / evidence sheets → **V2/V3/V4 result cards (strongest card reference)**
- **Take:** black ground; **light high-contrast display serif at large size**; **italic serif status words** ("Unverified", "Excerpt A"); a paper sheet with punched holes; **file tabs on the right edge in saturated colours**; an overlapping **pink excerpt sheet**; a torn **yellow receipt** slip; stamp marks; tiny corner metadata strings; a saturated **cobalt** panel behind the paper.
- **Build as:**
  - **Match result = a paper sheet.** Status is an italic serif word with a stamp: *Matched*, *Possibly related*, *No known match*.
  - **Other-language versions = file tabs on the sheet's right edge** (one tab per language; the active language's tab is raised).
  - **Evidence receipts (neighbors) = an overlapping excerpt sheet.**
  - **Similarity score and thresholds = a torn receipt slip.**
  - Corner metadata strings show source, date, `pair_id`.
  - A cobalt panel behind the Paper sheet can act as the "evidence desk" colour.
- **Skip:** the exact pink/yellow/blue unless they pass your palette test; fake mono lorem text.

### ref-11: Stacked folder tabs → **navigation and the gap texture**
- **Take:** **overlapping folders with notched tabs**; paper grain; a large rotated title along an edge; **dither/pixel-glitch fragments**; edge labels.
- **Build as:** desktop navigation = stacked folder tabs (V0–V5), each tab labelled by name (not code numbers); paper grain on Paper panels; the **gap texture = dithered pixel static** (replaces generic radio static and doubles as the non-colour cue for accessibility).
- **Skip:** the muted olive/khaki palette; barcode and `CODE_00x //` labelling (decoration).

### ref-12: Arc timeline → **scrubbers and chapter progress**
- **Take:** a **dotted arc with nodes**; one active node enlarged with a big numeral; inactive nodes in quiet grey; hover highlight; light serif numerals.
- **Build as:** the **α scrubber in V1** (nodes at α = 0, .25, .5, .75, 1; the active value large; the galaxy morphs as you move) and the **time scrubber in V4**. The **Proof page (V5)** is the light, editorial "Paper world" using this ref's light surface and serif numerals, with highlights in a deepened Lamp amber (not terracotta).
- **Skip:** illustration imagery.

## Combined system (resolves the references into one look)

- **World 1: night (V0, V1, V4 backdrop):** ref-01 colour and glow, ref-02 frames and arcs, ref-05 dot matrix, ref-04 annotations.
- **World 2: paper evidence (V2, V3, V4 cards, V5):** ref-10 sheets, tabs, stamps, slips, ref-11 grain and folders, ref-12 light editorial for V5.
- **Bridge:** the torn edge (ref-02) between worlds; dotted arcs/strings (ref-02, ref-03, ref-09) connect items across them.
- **Semantics:** light = warned; dithered dark = gap; flat dark = no data; Static (alarm hue) only for gaps and risk. Everything else is neutral or Paper.
- **Type:** display = light high-contrast serif for statuses and big numerals (ref-10/12); condensed bold grotesque for chapter titles (ref-04); body = readable serif/sans pair as in `UI.md`; italic serif for annotations. Indic scripts must render in matching Noto families.

## Sampling checklist (fill into `NOTES.md`)

Night navy, gold core/halo, border hairline, Paper tone, cobalt, Static candidate (rust vs pink), annotation line weight, grain intensity, glow radius ratio, display-serif contrast/size ratio.
