import { createArcScrubber } from "../components/ArcScrubber";
import type { AppDataBundle } from "../lib/data";
import { clusterChipLabel, labelScamType } from "../lib/script";
import type { LineageCluster } from "../lib/types";

export function renderV4Lineage(container: HTMLElement, bundle: AppDataBundle): void {
  container.innerHTML = "";
  const clusterById = new Map(bundle.clusters.map((c) => [c.cluster_id, c]));
  const lineages = [...bundle.lineage].sort((a, b) => {
    const aEm = a.emerging.length > 0 ? 1 : 0;
    const bEm = b.emerging.length > 0 ? 1 : 0;
    if (aEm !== bEm) return bEm - aEm;
    const aNamed = (clusterById.get(a.cluster_id)?.scam_type ?? "other") !== "other" ? 1 : 0;
    const bNamed = (clusterById.get(b.cluster_id)?.scam_type ?? "other") !== "other" ? 1 : 0;
    if (aNamed !== bNamed) return bNamed - aNamed;
    if (a.emerging.length !== b.emerging.length) return b.emerging.length - a.emerging.length;
    return b.nodes.length - a.nodes.length;
  });
  if (!lineages.length) {
    container.innerHTML = `<p style="color:var(--fog);">No dated lineage clusters available yet.</p>`;
    return;
  }

  const featuredLineages = lineages.slice(0, 8);
  let activeCid = featuredLineages[0].cluster_id;
  let mode: "strings" | "ribbons" = "strings";
  let showAll = false;
  let timeCutIdx = -1;

  const header = document.createElement("div");
  header.innerHTML = `
    <h1 class="chapter-title" style="font-size:clamp(30px,4.5vw,46px);margin:4px 0 8px;">
      Lineage board: how one scam travels across scripts and days
    </h1>
    <p class="prose-limit" style="color:var(--fog);margin:0 0 12px;font-family:var(--font-body);font-size:17px;">
      Each dated item links back to its closest earlier variant in another language. Emerging items have no matching warning below threshold.
    </p>
  `;

  const topControls = document.createElement("div");
  topControls.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;margin-bottom:14px;";

  const clusterRail = document.createElement("div");
  clusterRail.style.cssText = "display:flex;flex-wrap:wrap;gap:6px;";

  const modeBtn = document.createElement("button");
  modeBtn.type = "button";
  modeBtn.style.cssText = "min-height:44px;padding:6px 12px;background:var(--harbor);color:var(--lamp);border:1px solid var(--harbor-edge);cursor:pointer;font-size:13px;";

  topControls.append(clusterRail, modeBtn);

  const boardWrap = document.createElement("div");
  boardWrap.style.cssText = "border:1px solid var(--harbor-edge);background:#EFEAE0;padding:14px;overflow-x:auto;";

  const scrubberWrap = document.createElement("div");
  scrubberWrap.style.cssText = "margin-top:14px;display:flex;flex-direction:column;align-items:center;";

  container.append(header, topControls, boardWrap, scrubberWrap);

  const renderBoard = () => {
    const lin: LineageCluster = lineages.find((l) => l.cluster_id === activeCid) ?? lineages[0];
    const clObj = bundle.clusters.find((c) => c.cluster_id === lin.cluster_id);
    modeBtn.textContent = mode === "strings" ? "Switch to ribbon flow view" : "Switch to anchor & strings board";

    clusterRail.innerHTML = "";
    const featuredCls = featuredLineages.map((x) => clusterById.get(x.cluster_id)).filter((x): x is NonNullable<typeof x> => Boolean(x));
    featuredLineages.forEach((l) => {
      const cl = clusterById.get(l.cluster_id);
      const active = l.cluster_id === lin.cluster_id;
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = cl ? clusterChipLabel(cl, bundle.gapMatrix, featuredCls) : labelScamType(l.cluster_id);
      b.style.cssText = `
        min-height:40px;padding:6px 12px;cursor:pointer;font-size:13px;
        border:1px solid ${active ? "var(--lamp)" : "var(--harbor-edge)"};
        background:${active ? "rgba(154,90,18,0.10)" : "var(--harbor)"};
        color:${active ? "var(--lamp)" : "var(--fog)"};
      `;
      b.addEventListener("click", () => {
        activeCid = l.cluster_id;
        timeCutIdx = -1;
        renderBoard();
      });
      clusterRail.appendChild(b);
    });

    const sortedNodes = [...lin.nodes].sort((a, b) => a.date.localeCompare(b.date));
    const cappedNodes = showAll ? sortedNodes : sortedNodes.slice(0, 40);
    const dates = [...new Set(cappedNodes.map((n) => n.date))].sort();
    if (timeCutIdx < 0 || timeCutIdx >= dates.length) timeCutIdx = Math.max(0, dates.length - 1);
    const maxDate = dates[timeCutIdx] ?? "9999-99-99";
    const visibleNodes = cappedNodes.filter((n) => n.date <= maxDate);
    const emergingSet = new Set(lin.emerging);

    boardWrap.innerHTML = "";

    if (!visibleNodes.length) {
      boardWrap.innerHTML = `<p style="color:var(--fog);">No dated nodes in this cluster.</p>`;
      return;
    }

    if (mode === "ribbons") {
      // Tapered ribbons from anchor language out to target languages (ref-04)
      const anchor = visibleNodes[0];
      const byLang = new Map<string, number>();
      visibleNodes.forEach((n) => byLang.set(n.lang, (byLang.get(n.lang) ?? 0) + 1));
      const entries = [...byLang.entries()];
      const ns = "http://www.w3.org/2000/svg";
      const svg = document.createElementNS(ns, "svg");
      const H = Math.max(240, entries.length * 46 + 40);
      svg.setAttribute("viewBox", `0 0 760 ${H}`);
      svg.style.cssText = "width:100%;min-width:520px;height:auto;";

      svg.innerHTML = `<text x="24" y="34" fill="#9A5A12" font-family="Cormorant Garamond, serif" font-size="24" font-style="italic">Origin: ${bundle.langNames[anchor.lang]?.en ?? anchor.lang} (${anchor.date})</text>`;
      entries.forEach(([lg, cnt], idx) => {
        const yEnd = 68 + idx * 44;
        const w = Math.min(22, 4 + cnt * 3);
        const hasEm = visibleNodes.some((n) => n.lang === lg && emergingSet.has(n.id));
        const col = hasEm ? "#B23A46" : "#9A5A12";
        const path = document.createElementNS(ns, "path");
        path.setAttribute("d", `M 140 ${H / 2} C 340 ${H / 2}, 420 ${yEnd}, 610 ${yEnd}`);
        path.setAttribute("fill", "none");
        path.setAttribute("stroke", col);
        path.setAttribute("stroke-opacity", hasEm ? "0.88" : "0.6");
        path.setAttribute("stroke-width", String(w));
        svg.appendChild(path);

        const lbl = document.createElementNS(ns, "text");
        lbl.setAttribute("x", "624");
        lbl.setAttribute("y", String(yEnd + 4));
        lbl.setAttribute("fill", "#1C2534");
        lbl.setAttribute("font-size", "13");
        lbl.textContent = `${bundle.langNames[lg]?.en ?? lg} (${cnt})${hasEm ? " · emerging" : ""}`;
        svg.appendChild(lbl);
      });
      boardWrap.appendChild(svg);
    } else {
      // Anchor-and-Strings board (ref-09 + ref-10 Paper sheets)
      const W = 880;
      const H = Math.max(460, Math.ceil(visibleNodes.length / 3) * 165 + 160);
      const ns = "http://www.w3.org/2000/svg";
      const stage = document.createElement("div");
      stage.style.cssText = `position:relative;width:${W}px;height:${H}px;margin:0 auto;`;

      const svg = document.createElementNS(ns, "svg");
      svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
      svg.style.cssText = "position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:1;";

      const anchor = visibleNodes.find((n) => n.id === clObj?.medoid_id) ?? visibleNodes[0];
      const posMap = new Map<string, [number, number]>();
      const anchorPos: [number, number] = [W / 2, 74];
      posMap.set(anchor.id, anchorPos);

      const others = visibleNodes.filter((n) => n.id !== anchor.id);
      others.forEach((n, idx) => {
        const col = idx % 3;
        const row = Math.floor(idx / 3);
        const x = 148 + col * 290;
        const y = 240 + row * 160;
        posMap.set(n.id, [x, y]);
      });

      // Draw taut Static strings + similarity delta pill badges (ref-09)
      lin.edges.forEach((ed) => {
        const p1 = posMap.get(ed.from);
        const p2 = posMap.get(ed.to);
        if (!p1 || !p2) return;
        const line = document.createElementNS(ns, "line");
        line.setAttribute("x1", String(p1[0]));
        line.setAttribute("y1", String(p1[1]));
        line.setAttribute("x2", String(p2[0]));
        line.setAttribute("y2", String(p2[1]));
        line.setAttribute("stroke", "#B23A46");
        line.setAttribute("stroke-width", "1.4");
        line.setAttribute("stroke-opacity", "0.78");
        svg.appendChild(line);

        const mx = (p1[0] + p2[0]) / 2;
        const my = (p1[1] + p2[1]) / 2;
        const pill = document.createElementNS(ns, "rect");
        pill.setAttribute("x", String(mx - 22));
        pill.setAttribute("y", String(my - 11));
        pill.setAttribute("width", "44");
        pill.setAttribute("height", "16");
        pill.setAttribute("rx", "3");
        pill.setAttribute("fill", "#EFEAE0");
        pill.setAttribute("stroke", "#B23A46");
        pill.setAttribute("stroke-opacity", "0.65");
        svg.appendChild(pill);

        const tag = document.createElementNS(ns, "text");
        tag.setAttribute("x", String(mx));
        tag.setAttribute("y", String(my + 1));
        tag.setAttribute("text-anchor", "middle");
        tag.setAttribute("fill", "#9A5A12");
        tag.setAttribute("font-size", "10.5");
        tag.setAttribute("font-family", "Inter, sans-serif");
        tag.textContent = `Δ ${ed.sim_delta.toFixed(2)}`;
        svg.appendChild(tag);
      });

      stage.appendChild(svg);

      visibleNodes.forEach((n) => {
        const pos = posMap.get(n.id);
        if (!pos) return;
        const item = bundle.corpusById.get(n.id);
        const isAnchor = n.id === anchor.id;
        const isEm = emergingSet.has(n.id);

        const card = document.createElement("div");
        card.className = `paper-surface${isEm ? " gap-pulse" : ""}`;
        card.style.cssText = `
          position:absolute;
          left:${pos[0] - 125}px;
          top:${pos[1] - 46}px;
          width:250px;
          padding:10px 12px;
          border:${isEm ? "2px solid var(--static)" : isAnchor ? "2px solid var(--lamp)" : "1px solid var(--rule-paper)"};
          box-shadow:0 8px 20px rgba(28,37,52,0.14);
          z-index:${isAnchor ? 3 : 2};
        `;
        card.innerHTML = `
          <span style="position:absolute;top:-5px;left:12px;width:9px;height:9px;border-radius:50%;background:#B23A46;border:1px solid #FFFDF8;"></span>
          <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--ink-muted);">
            <strong>${bundle.langNames[n.lang]?.en ?? n.lang}</strong>
            <span class="tabular">${n.date}</span>
          </div>
          <div style="font-family:var(--font-body);font-size:13px;margin:4px 0;">
            ${(item?.text ?? n.id).slice(0, 95)}…
          </div>
          ${
            isEm
              ? `<div style="background:var(--receipt);padding:3px 6px;font-size:11px;font-style:italic;border-left:2px solid var(--static);">Same scam, no matching warning yet</div>`
              : isAnchor
                ? `<div style="font-size:11px;color:var(--cobalt);font-weight:600;">Anchor variant</div>`
                : ""
          }
        `;
        stage.appendChild(card);
      });

      boardWrap.appendChild(stage);
    }

    if (sortedNodes.length > 40) {
      const moreBtn = document.createElement("button");
      moreBtn.type = "button";
      moreBtn.textContent = showAll ? "Collapse to 40 nodes" : `Show all ${sortedNodes.length} nodes`;
      moreBtn.style.cssText = "margin-top:10px;padding:6px 12px;background:var(--harbor);color:var(--fog);border:1px solid var(--harbor-edge);cursor:pointer;font-size:12px;";
      moreBtn.addEventListener("click", () => {
        showAll = !showAll;
        renderBoard();
      });
      boardWrap.appendChild(moreBtn);
    }

    // Bottom time scrubber (ref-12 / ref-05)
    scrubberWrap.innerHTML = "";
    if (dates.length > 1) {
      const tickNodes = dates.slice(-5).map((d) => ({ value: d, label: d.slice(5) }));
      const activeTick = Math.max(0, tickNodes.findIndex((t) => t.value === maxDate));
      scrubberWrap.appendChild(
        createArcScrubber(tickNodes, activeTick >= 0 ? activeTick : tickNodes.length - 1, (_i, node) => {
          timeCutIdx = dates.indexOf(node.value);
          renderBoard();
        }),
      );
    }
  };

  modeBtn.addEventListener("click", () => {
    mode = mode === "strings" ? "ribbons" : "strings";
    renderBoard();
  });

  renderBoard();
}
