import type { GapCell, LangMeta, LangRegions } from "../lib/types";

const FAMILY_BORDER: Record<string, string> = {
  "Indo-Aryan": "#94A3C4",
  Dravidian: "#7CC6B8",
  Austroasiatic: "#D7B47B",
  "Sino-Tibetan": "#B99CE0",
  "Indo-European": "#B8C2D8",
};

function hexPoints(cx: number, cy: number, r: number): string {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const angle = (Math.PI / 180) * (60 * i - 30);
    pts.push(`${(cx + r * Math.cos(angle)).toFixed(1)},${(cy + r * Math.sin(angle)).toFixed(1)}`);
  }
  return pts.join(" ");
}

export function createHexLanguageDock(
  langNames: Record<string, LangMeta>,
  langRegions: LangRegions,
  cellByLang: Map<string, GapCell>,
  speakers: Record<string, number>,
  selectedLang: string | null,
  onSelectLang: (lang: string) => void,
): HTMLElement {
  const wrap = document.createElement("div");
  wrap.className = "hex-dock-wrap";

  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 540 365");
  svg.style.width = "100%";
  svg.style.maxWidth = "520px";
  svg.style.height = "auto";
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Language hex tile map of 22 scheduled Indian languages and English");

  // Dither static pattern for gap tiles (ref-11 accessibility texture)
  const defs = document.createElementNS(ns, "defs");
  const pat = document.createElementNS(ns, "pattern");
  pat.setAttribute("id", "hex-gap-dither");
  pat.setAttribute("width", "6");
  pat.setAttribute("height", "6");
  pat.setAttribute("patternUnits", "userSpaceOnUse");
  pat.innerHTML = `<rect width="6" height="6" fill="#1b142c"/><rect x="0" y="0" width="2" height="2" fill="#E0457B" fill-opacity="0.72"/><rect x="3" y="3" width="2" height="2" fill="#E0457B" fill-opacity="0.45"/>`;
  defs.appendChild(pat);
  svg.appendChild(defs);

  const r = 26;
  const dx = Math.sqrt(3) * r + 4;
  const dy = 1.5 * r + 4;

  const tooltip = document.createElement("div");
  tooltip.style.fontSize = "13px";
  tooltip.style.color = "var(--fog)";
  tooltip.style.minHeight = "22px";
  tooltip.style.marginTop = "6px";
  tooltip.textContent = "Tap or hover any language hex to inspect warning and report counts.";

  for (const [code, info] of Object.entries(langRegions.languages)) {
    const [gx, gy] = info.hex_xy;
    const cx = 48 + gx * dx + (gy % 2 === 1 ? dx * 0.5 : 0);
    const cy = 40 + gy * dy;
    const cell = cellByLang.get(code);
    const status = cell?.status ?? "nodata";
    const meta = langNames[code];

    const g = document.createElementNS(ns, "g");
    g.setAttribute("tabindex", "0");
    g.setAttribute("role", "button");
    g.setAttribute("aria-label", `${meta.en} (${meta.native}): ${status}, ${cell?.warnings ?? 0} warnings, ${cell?.reports ?? 0} reports`);
    g.style.cursor = "pointer";

    const poly = document.createElementNS(ns, "polygon");
    poly.setAttribute("points", hexPoints(cx, cy, r));

    if (status === "warned") {
      poly.setAttribute("fill", "#F4C77B");
      poly.setAttribute("fill-opacity", "0.9");
    } else if (status === "gap") {
      poly.setAttribute("fill", "url(#hex-gap-dither)");
      poly.setAttribute("class", "gap-pulse");
    } else {
      poly.setAttribute("fill", "#152142");
    }

    const famColor = FAMILY_BORDER[info.family] ?? "#94A3C4";
    poly.setAttribute("stroke", selectedLang === code ? "#FFE8B3" : status === "gap" ? "#E0457B" : famColor);
    poly.setAttribute("stroke-width", selectedLang === code ? "2.4" : "1.1");
    poly.setAttribute("stroke-opacity", selectedLang === code ? "1" : "0.65");
    g.appendChild(poly);

    const lbl = document.createElementNS(ns, "text");
    lbl.setAttribute("x", String(cx));
    lbl.setAttribute("y", String(cy + 4));
    lbl.setAttribute("text-anchor", "middle");
    lbl.setAttribute("font-family", "Inter, sans-serif");
    lbl.setAttribute("font-weight", "600");
    lbl.setAttribute("font-size", "11");
    lbl.setAttribute("fill", status === "warned" ? "#191B22" : "#F0ECE3");
    lbl.textContent = meta.short;
    g.appendChild(lbl);

    const showTip = () => {
      const spk = speakers[code] ? `${(speakers[code] / 1e6).toFixed(1)}M L1` : "";
      const note =
        status === "warned"
          ? `${cell?.warnings ?? 0} warnings indexed`
          : status === "gap"
            ? `${cell?.reports ?? 0} reports, 0 warnings in index`
            : "no public feed/advisory found";
      tooltip.textContent = `${meta.en} (${meta.native}) · ${info.family} · ${spk} · ${note}`;
    };

    g.addEventListener("mouseenter", showTip);
    g.addEventListener("focus", showTip);
    g.addEventListener("click", () => {
      showTip();
      onSelectLang(code);
    });
    g.addEventListener("keydown", (ev: KeyboardEvent) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        showTip();
        onSelectLang(code);
      }
    });

    svg.appendChild(g);
  }

  // Family & status legend
  const legend = document.createElement("div");
  legend.style.display = "flex";
  legend.style.flexWrap = "wrap";
  legend.style.gap = "12px";
  legend.style.fontSize = "12px";
  legend.style.color = "var(--fog)";
  legend.style.marginTop = "8px";
  legend.innerHTML = `
    <span><i style="display:inline-block;width:10px;height:10px;background:#F4C77B;vertical-align:middle;margin-right:4px;"></i>Warned</span>
    <span><i class="dither-gap" style="display:inline-block;width:10px;height:10px;border:1px solid #E0457B;vertical-align:middle;margin-right:4px;"></i>Gap (reported, no warning)</span>
    <span><i style="display:inline-block;width:10px;height:10px;background:#152142;border:1px solid rgba(148,163,196,0.5);vertical-align:middle;margin-right:4px;"></i>No data</span>
    <span>Border tint = language family</span>
  `;

  wrap.append(svg, tooltip, legend);
  return wrap;
}
