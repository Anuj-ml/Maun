export interface ArcScrubberNode<T> {
  value: T;
  label: string;
  caption?: string;
}

export function createArcScrubber<T>(
  nodes: ArcScrubberNode<T>[],
  activeIdx: number,
  onSelect: (idx: number, node: ArcScrubberNode<T>) => void,
  accentColor = "#9A5A12",
  textColor = "#1C2534",
): HTMLElement {
  const wrap = document.createElement("div");
  wrap.className = "arc-scrubber";
  wrap.style.width = "100%";
  wrap.style.maxWidth = "560px";

  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 560 128");
  svg.style.width = "100%";
  svg.style.height = "auto";
  svg.style.overflow = "visible";

  // Quadratic arc from (32, 104) through control (280, 22) to (528, 104)
  const arc = document.createElementNS(ns, "path");
  arc.setAttribute("d", "M 20 110 Q 280 28 540 110");
  arc.setAttribute("fill", "none");
  arc.setAttribute("stroke", textColor);
  arc.setAttribute("stroke-opacity", "0.42");
  arc.setAttribute("stroke-width", "1.2");
  arc.setAttribute("stroke-dasharray", "2.5 4");
  svg.appendChild(arc);

  const n = nodes.length;
  function pointAt(t: number): [number, number] {
    const x0 = 42, y0 = 102, cx = 280, cy = 36, x1 = 518, y1 = 102;
    const mt = 1 - t;
    const x = mt * mt * x0 + 2 * mt * t * cx + t * t * x1;
    const y = mt * mt * y0 + 2 * mt * t * cy + t * t * y1;
    return [x, y];
  }

  let current = activeIdx;

  const render = () => {
    svg.querySelectorAll(".arc-node").forEach((el) => el.remove());
    nodes.forEach((node, idx) => {
      const t = n === 1 ? 0.5 : idx / (n - 1);
      const [x, y] = pointAt(t);
      const isActive = idx === current;

      const g = document.createElementNS(ns, "g");
      g.setAttribute("class", "arc-node");
      g.setAttribute("tabindex", "0");
      g.setAttribute("role", "button");
      g.setAttribute("aria-label", `${node.label}${node.caption ? ` ${node.caption}` : ""}`);
      g.setAttribute("aria-pressed", isActive ? "true" : "false");
      g.style.cursor = "pointer";

      // Invisible 44px hit target
      const hit = document.createElementNS(ns, "circle");
      hit.setAttribute("cx", String(x));
      hit.setAttribute("cy", String(y));
      hit.setAttribute("r", "22");
      hit.setAttribute("fill", "transparent");
      g.appendChild(hit);

      const dot = document.createElementNS(ns, "circle");
      dot.setAttribute("cx", String(x));
      dot.setAttribute("cy", String(y));
      dot.setAttribute("r", isActive ? "5.5" : "3.5");
      dot.setAttribute("fill", isActive ? accentColor : textColor);
      dot.setAttribute("fill-opacity", isActive ? "1" : "0.65");
      g.appendChild(dot);

      const lbl = document.createElementNS(ns, "text");
      lbl.setAttribute("x", String(x));
      lbl.setAttribute("y", String(y - (isActive ? 18 : 14)));
      lbl.setAttribute("text-anchor", "middle");
      lbl.setAttribute("font-family", "Cormorant Garamond, Georgia, serif");
      lbl.setAttribute("font-weight", isActive ? "600" : "300");
      lbl.setAttribute("font-size", isActive ? "36" : "20");
      lbl.setAttribute("fill", isActive ? accentColor : textColor);
      lbl.setAttribute("fill-opacity", isActive ? "1" : "0.62");
      lbl.textContent = node.label;
      g.appendChild(lbl);

      if (node.caption) {
        const cap = document.createElementNS(ns, "text");
        cap.setAttribute("x", String(x));
        cap.setAttribute("y", String(y + 18));
        cap.setAttribute("text-anchor", "middle");
        cap.setAttribute("font-family", "Inter, sans-serif");
        cap.setAttribute("font-size", "11");
        cap.setAttribute("fill", textColor);
        cap.setAttribute("fill-opacity", isActive ? "0.9" : "0.45");
        cap.textContent = node.caption;
        g.appendChild(cap);
      }

      const activate = () => {
        current = idx;
        render();
        onSelect(idx, node);
      };
      g.addEventListener("click", activate);
      g.addEventListener("keydown", (ev: KeyboardEvent) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          activate();
        } else if (ev.key === "ArrowRight" && idx < n - 1) {
          ev.preventDefault();
          current = idx + 1;
          render();
          onSelect(current, nodes[current]);
        } else if (ev.key === "ArrowLeft" && idx > 0) {
          ev.preventDefault();
          current = idx - 1;
          render();
          onSelect(current, nodes[current]);
        }
      });

      svg.appendChild(g);
    });
  };

  render();
  wrap.appendChild(svg);
  return wrap;
}
