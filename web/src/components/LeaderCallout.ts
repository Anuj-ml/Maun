export function createCometGlyphSvg(
  before: number,
  after: number,
  label: string,
  color: string,
  inkColor: string,
): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 280 42");
  svg.style.width = "100%";
  svg.style.maxWidth = "280px";
  svg.style.height = "auto";

  const xStart = 18 + Math.max(0, Math.min(1, before)) * 220;
  const xEnd = 18 + Math.max(0, Math.min(1, after)) * 220;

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
  track.setAttribute("x1", "18");
  track.setAttribute("y1", "26");
  track.setAttribute("x2", "238");
  track.setAttribute("y2", "26");
  track.setAttribute("stroke", inkColor);
  track.setAttribute("stroke-opacity", "0.16");
  track.setAttribute("stroke-width", "1");
  svg.appendChild(track);

  // Tapered comet tail
  const lo = Math.min(xStart, xEnd);
  const hi = Math.max(xStart, xEnd);
  const tail = document.createElementNS(ns, "polygon");
  const pts = xEnd >= xStart
    ? `${lo},26 ${hi},21.5 ${hi},30.5`
    : `${hi},26 ${lo},21.5 ${lo},30.5`;
  tail.setAttribute("points", pts);
  tail.setAttribute("fill", `url(#${gradId})`);
  svg.appendChild(tail);

  const head = document.createElementNS(ns, "circle");
  head.setAttribute("cx", String(xEnd));
  head.setAttribute("cy", "26");
  head.setAttribute("r", "5");
  head.setAttribute("fill", color);
  svg.appendChild(head);

  const txt = document.createElementNS(ns, "text");
  txt.setAttribute("x", "18");
  txt.setAttribute("y", "13");
  txt.setAttribute("font-family", "Newsreader, Georgia, serif");
  txt.setAttribute("font-style", "italic");
  txt.setAttribute("font-size", "12");
  txt.setAttribute("fill", inkColor);
  txt.textContent = `${label}: ${(before * 100).toFixed(1)}% → ${(after * 100).toFixed(1)}%`;
  svg.appendChild(txt);

  return svg;
}

export function createLeaderCallout(label: string, value: string, accent = "#F4C77B"): HTMLElement {
  const row = document.createElement("div");
  row.style.display = "flex";
  row.style.alignItems = "center";
  row.style.gap = "10px";

  const left = document.createElement("div");
  left.innerHTML = `<span class="italic-annot" style="font-size:15px;">${label}</span> <span class="serif-numeral tabular" style="font-size:32px;color:${accent};margin-left:6px;">${value}</span>`;

  const ns = "http://www.w3.org/2000/svg";
  const line = document.createElementNS(ns, "svg");
  line.setAttribute("viewBox", "0 0 80 18");
  line.style.width = "64px";
  line.style.height = "16px";
  line.style.flexShrink = "0";
  line.innerHTML = `<polyline points="0,12 56,12 68,6 76,6" fill="none" stroke="currentColor" stroke-opacity="0.45" stroke-width="1"/><circle cx="76" cy="6" r="2.5" fill="${accent}"/>`;

  row.append(left, line);
  return row;
}
