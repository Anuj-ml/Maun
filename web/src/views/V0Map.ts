import * as d3 from "d3";
import { createHexLanguageDock } from "../components/HexLanguageDock";
import { createTornEdgeSvg } from "../components/TornEdge";
import type { AppDataBundle } from "../lib/data";
import { clusterChipLabel, formatIndianNumber, rankFeaturedClusters } from "../lib/script";
import type { GapCell, ViewId } from "../lib/types";

export function renderV0Map(
  container: HTMLElement,
  bundle: AppDataBundle,
  onNavigate: (view: ViewId) => void,
): void {
  container.innerHTML = "";
  const clusters = rankFeaturedClusters(bundle.clusters, bundle.gapMatrix);
  if (!clusters.length) {
    container.innerHTML = `<p style="color:var(--fog);">No cluster data available yet.</p>`;
    return;
  }

  const featured = clusters.slice(0, 8);
  let activeClusterId = featured[0].cluster_id;
  let mapMode: "glow" | "dots" = "glow";
  let selectedLang: string | null = null;

  const hero = document.createElement("section");
  hero.style.cssText = "display:grid;grid-template-columns:1fr;gap:20px;align-items:start;";

  const header = document.createElement("div");
  header.innerHTML = `
    <h1 class="chapter-title" style="font-size:clamp(34px,5.2vw,58px);margin:4px 0 8px;max-width:18ch;">
      Scams speak every Indian language. Warnings don't.
    </h1>
    <p class="prose-limit" style="color:var(--fog);margin:0 0 12px;font-family:var(--font-body);font-size:18px;">
      Warm gold shows languages where a verified warning is indexed. Dithered static shows where news reports appear with no warning in our index.
    </p>
  `;

  // Cluster picker rail + map mode toggle
  const controls = document.createElement("div");
  controls.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;margin-bottom:8px;";

  const rail = document.createElement("div");
  rail.setAttribute("role", "radiogroup");
  rail.setAttribute("aria-label", "Select scam cluster");
  rail.style.cssText = "display:flex;flex-wrap:wrap;gap:6px;";

  const modeBtn = document.createElement("button");
  modeBtn.type = "button";
  modeBtn.style.cssText = "min-height:44px;padding:6px 12px;background:var(--harbor);color:var(--fog);border:1px solid var(--harbor-edge);cursor:pointer;font-size:13px;";

  controls.append(rail, modeBtn);

  const stageGrid = document.createElement("div");
  stageGrid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:20px;align-items:start;";

  const mapCard = document.createElement("div");
  mapCard.style.cssText = "border:1px solid var(--harbor-edge);background:radial-gradient(circle at 48% 46%, rgba(255,253,248,0.92), rgba(239,234,224,0.96));padding:12px;position:relative;";

  const rightCol = document.createElement("div");
  rightCol.style.cssText = "display:flex;flex-direction:column;gap:14px;";

  const statBlock = document.createElement("div");
  statBlock.style.cssText = "border:1px solid var(--harbor-edge);background:var(--harbor);padding:14px 16px;";

  const dockCard = document.createElement("div");
  dockCard.style.cssText = "border:1px solid var(--harbor-edge);background:rgba(255,253,248,0.92);padding:14px;";

  const detailCard = document.createElement("div");
  detailCard.style.cssText = "border:1px solid var(--harbor-edge);background:rgba(255,253,248,0.92);padding:12px 14px;font-size:14px;color:var(--fog);";

  rightCol.append(statBlock, dockCard, detailCard);
  stageGrid.append(mapCard, rightCol);

  const mapNote = document.createElement("p");
  mapNote.style.cssText = "font-size:13px;color:var(--fog);margin:10px 0 0;";
  mapNote.textContent = "States are coloured by dominant language. Many states speak several.";

  const torn = createTornEdgeSvg("#EFEAE0", "#FFFDF8");

  const ctaPaper = document.createElement("section");
  ctaPaper.className = "paper-surface";
  ctaPaper.style.cssText = "padding:18px 20px;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;";
  ctaPaper.innerHTML = `
    <div>
      <div class="italic-annot" style="font-size:22px;">Have a suspicious forward right now?</div>
      <div style="font-size:14px;color:var(--ink-muted);">Match any Indian-language forward against human-authored advisories, with no hallucination.</div>
    </div>
  `;
  const checkBtn = document.createElement("button");
  checkBtn.type = "button";
  checkBtn.textContent = "Open Check sheet";
  checkBtn.style.cssText = "min-height:44px;padding:10px 18px;background:var(--cobalt);color:#fff;border:none;cursor:pointer;font-weight:600;font-size:14px;";
  checkBtn.addEventListener("click", () => onNavigate("check"));
  ctaPaper.appendChild(checkBtn);

  hero.append(header, controls, stageGrid, mapNote, torn, ctaPaper);
  container.appendChild(hero);

  const renderState = () => {
    modeBtn.textContent = mapMode === "glow" ? "Switch to dot-matrix map" : "Switch to night-glow map";

    rail.innerHTML = "";
    featured.forEach((cl) => {
      const active = cl.cluster_id === activeClusterId;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", active ? "true" : "false");
      btn.textContent = clusterChipLabel(cl, bundle.gapMatrix, featured);
      btn.style.cssText = `
        min-height:40px;padding:6px 12px;cursor:pointer;font-size:13px;
        border:1px solid ${active ? "var(--lamp)" : "var(--harbor-edge)"};
        background:${active ? "rgba(154,90,18,0.10)" : "var(--harbor)"};
        color:${active ? "var(--lamp)" : "var(--fog)"};
      `;
      btn.addEventListener("click", () => {
        activeClusterId = cl.cluster_id;
        renderState();
      });
      rail.appendChild(btn);
    });

    const cellByLang = new Map<string, GapCell>();
    for (const c of bundle.gapMatrix.cells) {
      if (c.cluster_id === activeClusterId) cellByLang.set(c.lang, c);
    }

    // Headline gap speaker stat (sum of L1 speakers in gap languages)
    let gapSpeakers = 0;
    const gapLangNames: string[] = [];
    const warnedLangNames: string[] = [];
    for (const [lg, c] of cellByLang.entries()) {
      if (c.status === "gap") {
        gapSpeakers += bundle.gapMatrix.speakers[lg] ?? 0;
        gapLangNames.push(bundle.langNames[lg]?.en ?? lg);
      } else if (c.status === "warned") {
        warnedLangNames.push(bundle.langNames[lg]?.en ?? lg);
      }
    }

    if (gapSpeakers > 0) {
      statBlock.innerHTML = `
        <div class="serif-numeral tabular" style="font-size:44px;color:var(--static);">≈ ${formatIndianNumber(gapSpeakers)}</div>
        <div style="font-size:15px;color:var(--ink-night);margin-top:4px;">
          speakers live where this scam is reported in news feeds, with no warning indexed in ${gapLangNames.join(", ")}.
        </div>
        <div style="font-size:12px;color:var(--fog);margin-top:6px;" title="Index-based estimate summing Census 2011 mother-tongue L1 speakers across languages marked 'gap' for this scam cluster.">
          Estimated, index-based (Census 2011 Table C-16). Warned in: ${warnedLangNames.join(", ") || "none yet"}.
        </div>
      `;
    } else {
      statBlock.innerHTML = `
        <div class="serif-numeral tabular" style="font-size:38px;color:var(--lamp);">No indexed gaps</div>
        <div style="font-size:15px;color:var(--ink-night);margin-top:4px;">
          For this cluster, no language currently has news reports without a matching warning in our index.
        </div>
        <div style="font-size:12px;color:var(--fog);margin-top:6px;">
          Warned in: ${warnedLangNames.join(", ") || "none"}. Languages without feeds remain marked no-data.
        </div>
      `;
    }

    // Render India Map SVG
    mapCard.innerHTML = "";
    const hoverInfo = document.createElement("div");
    hoverInfo.style.cssText = "font-size:13px;color:var(--fog);min-height:22px;margin-top:6px;";
    hoverInfo.textContent = "Hover or tap a state to see its dominant language and warning count.";

    if (bundle.indiaGeo) {
      const w = 520, h = 540;
      const svg = d3.select(mapCard).append("svg")
        .attr("viewBox", `0 0 ${w} ${h}`)
        .style("width", "100%")
        .style("height", "auto")
        .attr("role", "img")
        .attr("aria-label", "Map of India showing scam warning coverage by dominant state language");

      const defs = svg.append("defs");
      const pat = defs.append("pattern")
        .attr("id", "map-gap-dither")
        .attr("width", 8).attr("height", 8)
        .attr("patternUnits", "userSpaceOnUse");
      pat.append("rect").attr("width", 8).attr("height", 8).attr("fill", "#F4EDE1");
      pat.append("rect").attr("x", 0).attr("y", 0).attr("width", 1).attr("height", 1).attr("fill", "#B23A46").attr("fill-opacity", 0.55);
      pat.append("rect").attr("x", 4).attr("y", 4).attr("width", 1).attr("height", 1).attr("fill", "#B23A46").attr("fill-opacity", 0.32);

      const glow = defs.append("radialGradient").attr("id", "lamp-halo");
      glow.append("stop").attr("offset", "0%").attr("stop-color", "#C98A1E").attr("stop-opacity", 0.95);
      glow.append("stop").attr("offset", "35%").attr("stop-color", "#F2D9A4").attr("stop-opacity", 0.55);
      glow.append("stop").attr("offset", "100%").attr("stop-color", "#F2D9A4").attr("stop-opacity", 0);

      const proj = d3.geoMercator().fitExtent([[18, 16], [w - 18, h - 16]], bundle.indiaGeo);
      const pathGen = d3.geoPath(proj);

      const stateGroup = svg.append("g");
      stateGroup.selectAll("path")
        .data(bundle.indiaGeo.features)
        .join("path")
        .attr("d", (d) => pathGen(d) ?? "")
        .attr("fill", (d) => {
          const code = (d.properties as any)?.code as string;
          const lang = bundle.langRegions.state_dominant_lang[code] ?? "hi";
          const st = cellByLang.get(lang)?.status ?? "nodata";
          if (mapMode === "dots") return "#E4E7EA";
          if (st === "warned") return "rgba(242,217,164,0.70)";
          if (st === "gap") return "url(#map-gap-dither)";
          return "#E4E7EA";
        })
        .attr("stroke", (d) => {
          const code = (d.properties as any)?.code as string;
          const lang = bundle.langRegions.state_dominant_lang[code] ?? "hi";
          const st = cellByLang.get(lang)?.status ?? "nodata";
          return st === "warned" ? "rgba(154,90,18,0.45)" : st === "gap" ? "rgba(178,58,70,0.60)" : "rgba(28,37,52,0.18)";
        })
        .attr("stroke-width", 0.85)
        .style("transition", "fill 600ms ease, stroke 600ms ease")
        .style("cursor", "pointer")
        .on("mouseenter click", (_ev, d) => {
          const props = d.properties as { name?: string; code?: string };
          const lang = bundle.langRegions.state_dominant_lang[props.code ?? ""] ?? "hi";
          const cell = cellByLang.get(lang);
          const lmeta = bundle.langNames[lang];
          selectedLang = lang;
          hoverInfo.textContent = `${props.name ?? props.code}: dominant ${lmeta?.en ?? lang} (${lmeta?.native ?? ""}) · ${cell?.warnings ?? 0} warnings · ${cell?.reports ?? 0} reports (${cell?.status ?? "nodata"})`;
          renderLangDetail(lang, cell);
        });

      // Night-light glow cores & halos (ref-01) or dot-matrix grid (ref-05)
      const lightsGroup = svg.append("g").style("pointer-events", "none");
      bundle.indiaGeo.features.forEach((feat) => {
        const centroid = pathGen.centroid(feat);
        if (!Number.isFinite(centroid[0]) || !Number.isFinite(centroid[1])) return;
        const code = (feat.properties as any)?.code as string;
        const lang = bundle.langRegions.state_dominant_lang[code] ?? "hi";
        const cell = cellByLang.get(lang);
        const st = cell?.status ?? "nodata";

        if (mapMode === "glow") {
          if (st === "warned") {
            lightsGroup.append("circle").attr("cx", centroid[0]).attr("cy", centroid[1]).attr("r", 22).attr("fill", "url(#lamp-halo)");
            lightsGroup.append("circle").attr("cx", centroid[0]).attr("cy", centroid[1]).attr("r", 2.6).attr("fill", "#9A5A12");
          } else if (st === "gap") {
            lightsGroup.append("circle").attr("cx", centroid[0]).attr("cy", centroid[1]).attr("r", 4).attr("fill", "#B23A46").attr("class", "gap-pulse");
          }
        } else {
          // Dot-matrix cluster inside state centroid
          for (let dx = -6; dx <= 6; dx += 4) {
            for (let dy = -6; dy <= 6; dy += 4) {
              lightsGroup.append("circle")
                .attr("cx", centroid[0] + dx)
                .attr("cy", centroid[1] + dy)
                .attr("r", 1.35)
                .attr("fill", st === "warned" ? "#9A5A12" : st === "gap" ? "#B23A46" : "#B9C1CB");
            }
          }
        }
      });
    }
    mapCard.appendChild(hoverInfo);

    // Language hex tile dock (ref-08)
    dockCard.innerHTML = `<div class="italic-annot" style="font-size:18px;margin-bottom:8px;">All 22 scheduled languages + English</div>`;
    const dock = createHexLanguageDock(
      bundle.langNames,
      bundle.langRegions,
      cellByLang,
      bundle.speakers,
      selectedLang,
      (lg) => {
        selectedLang = lg;
        renderLangDetail(lg, cellByLang.get(lg));
      },
    );
    dockCard.appendChild(dock);

    if (selectedLang) {
      renderLangDetail(selectedLang, cellByLang.get(selectedLang));
    } else {
      detailCard.innerHTML = `<span style="color:var(--fog);">Select any state or language hex to inspect indexed warnings and circulation reports.</span>`;
    }
  };

  function renderLangDetail(lang: string, cell?: GapCell): void {
    const meta = bundle.langNames[lang];
    const items = bundle.corpus.filter((it) => it.lang === lang && (it.type === "warning" || it.type === "report")).slice(0, 3);
    const statusText =
      cell?.status === "warned"
        ? `Warned (${cell.warnings} warnings indexed)`
        : cell?.status === "gap"
          ? `Gap: reported in ${meta?.en ?? lang} (${cell.reports} reports), no warning in our index for ${meta?.en ?? lang}`
          : "No public feed/advisory found";

    detailCard.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;">
        <strong style="color:var(--ink-night);font-size:15px;">${meta?.en ?? lang} · ${meta?.native ?? ""}</strong>
        <span style="color:${cell?.status === "warned" ? "var(--lamp)" : cell?.status === "gap" ? "var(--static)" : "var(--fog)"};font-size:13px;">${statusText}</span>
      </div>
      ${
        items.length
          ? items
              .map(
                (it) => `<div style="padding:6px 0;border-top:1px solid var(--harbor-edge);font-size:13px;">
                  <span style="color:var(--lamp);">[${it.type}]</span> ${it.text.slice(0, 150)}
                </div>`,
              )
              .join("")
          : `<div style="font-size:13px;">No sample items indexed for this language.</div>`
      }
    `;
  }

  modeBtn.addEventListener("click", () => {
    mapMode = mapMode === "glow" ? "dots" : "glow";
    renderState();
  });

  renderState();
}
