export function createTornEdgeSvg(topColor = "#EFEAE0", bottomColor = "#FFFDF8"): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "torn-divider");
  svg.setAttribute("viewBox", "0 0 1200 24");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");

  const bg = document.createElementNS(ns, "rect");
  bg.setAttribute("width", "1200");
  bg.setAttribute("height", "24");
  bg.setAttribute("fill", topColor);
  svg.appendChild(bg);

  // Hand-crafted irregular torn-paper contour (ref-02)
  const pts: string[] = ["0,24", "0,14"];
  const heights = [10, 15, 9, 17, 11, 14, 7, 16, 12, 8, 15, 10, 17, 12, 9, 14, 18, 11, 8, 15, 10, 13, 9, 16, 11];
  for (let i = 1; i <= 40; i++) {
    const x = Math.round((i / 40) * 1200);
    const y = heights[i % heights.length];
    pts.push(`${x},${y}`);
  }
  pts.push("1200,24");

  const poly = document.createElementNS(ns, "polygon");
  poly.setAttribute("points", pts.join(" "));
  poly.setAttribute("fill", bottomColor);
  svg.appendChild(poly);

  return svg;
}
