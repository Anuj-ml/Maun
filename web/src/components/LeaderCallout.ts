export function createCometGlyphSvg(
  before: number,
  after: number,
  label: string,
  color: string,
  inkColor: string,
): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 360 44");
  svg.style.width = "100%";
  svg.style.maxWidth = "360px";
  svg.style.height = "auto";

  const xStart = 12 + Math.max(0, Math.min(1, before)) * 320;
  const xEnd = 12 + Math.max(0, Math.min(1, after)) * 320;

  const gradId = `comet_${Math.random().toString(36).slice(2, 8)}`;
  const defs = document.createElementNS(ns, "defs");
  const grad = document.createElementNS(ns, "linearGradient");
  grad.setAttribute("id", gradId);
  grad.setAttribute("x1", xStart < xEnd ? "0%" : "100%");
  grad.setAttribute("x2", xStart < xEnd ? "100%" : "0%");
  const s1 = document.createElementNS(ns, "stop");
  s1.setAttribute("offset", "0%");
  s1.setAttribute("stop-color", color);
  s1.setAttribute("stop-opacity", "0.12");
  const s2 = document.createElementNS(ns, "stop");
  s2.setAttribute("offset", "100%");
  s2.setAttribute("stop-color", color);
  s2.setAttribute("stop-opacity", "0.95");
  grad.append(s1, s2);
  defs.appendChild(grad);
  svg.appendChild(defs);

  // Baseline track
  const track = document.createElementNS(ns, "line");
  track.setAttribute("x1", "12");
  track.setAttribute("y1", "28");
  track.setAttribute("x2", "332");
  track.setAttribute("y2", "28");
  track.setAttribute("stroke", inkColor);
  track.setAttribute("stroke-opacity", "0.16");
  track.setAttribute("stroke-width", "1");
  svg.appendChild(track);

  // Tapered comet tail
  const lo = Math.min(xStart, xEnd);
  const hi = Math.max(xStart, xEnd);
  const tail = document.createElementNS(ns, "polygon");
  const pts = xEnd >= xStart
    ? `${lo},28 ${hi},23.5 ${hi},32.5`
    : `${hi},28 ${lo},23.5 ${lo},32.5`;
  tail.setAttribute("points", pts);
  tail.setAttribute("fill", `url(#${gradId})`);
  svg.appendChild(tail);

  const head = document.createElementNS(ns, "circle");
  head.setAttribute("cx", String(xEnd));
  head.setAttribute("cy", "28");
  head.setAttribute("r", "5");
  head.setAttribute("fill", color);
  svg.appendChild(head);

  const txt = document.createElementNS(ns, "text");
  txt.setAttribute("x", "12");
  txt.setAttribute("y", "14");
  txt.setAttribute("font-family", "Newsreader, Georgia, serif");
  txt.setAttribute("font-style", "italic");
  txt.setAttribute("font-size", "12.5");
  txt.setAttribute("fill", inkColor);
  txt.textContent = `${label}: ${(before * 100).toFixed(1)}% → ${(after * 100).toFixed(1)}%`;
  svg.appendChild(txt);

  return svg;
}

export function createLeaderCallout(label: string, value: string, accent = "#F4C77B"): HTMLElement {
  const row = document.createElement("div");
  row.style.display = "flex";
  row.style.flexDirection = "column";
  row.style.gap = "4px";

  const labelEl = document.createElement("div");
  labelEl.className = "italic-annot";
  labelEl.style.fontSize = "14px";
  labelEl.textContent = label;

  const valRow = document.createElement("div");
  valRow.style.display = "flex";
  valRow.style.alignItems = "center";
  valRow.style.gap = "10px";

  const valEl = document.createElement("span");
  valEl.className = "serif-numeral tabular";
  valEl.style.cssText = `font-size:32px;line-height:1;color:${accent};white-space:nowrap;`;
  valEl.textContent = value;

  const ns = "http://www.w3.org/2000/svg";
  const line = document.createElementNS(ns, "svg");
  line.setAttribute("viewBox", "0 0 80 18");
  line.style.width = "64px";
  line.style.height = "16px";
  line.style.flexShrink = "0";
  line.innerHTML = `<polyline points="0,12 56,12 68,6 76,6" fill="none" stroke="currentColor" stroke-opacity="0.45" stroke-width="1"/><circle cx="76" cy="6" r="2.5" fill="${accent}"/>`;

  valRow.append(valEl, line);
  row.append(labelEl, valRow);
  return row;
}
