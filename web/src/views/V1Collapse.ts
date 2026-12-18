import { createArcScrubber } from "../components/ArcScrubber";
import { createCometGlyphSvg, createLeaderCallout } from "../components/LeaderCallout";
import { ensureLayouts, type AppDataBundle } from "../lib/data";
import { labelScamType } from "../lib/script";
import type { CorpusItem, ViewId } from "../lib/types";

const SCRIPT_PALETTE: Record<string, string> = {
  devanagari: "#9A5A12",
  latin: "#2F5FA8",
  tamil: "#2E8073",
  bengali: "#A85832",
  gujarati: "#7256A8",
  odia: "#A84470",
  telugu: "#5B8A2E",
  malayalam: "#2E7C9A",
  gurmukhi: "#B07A12",
  arabic: "#6258A8",
  kannada: "#3E867F",
  olchiki: "#A84663",
  meeteimayek: "#3F8A5C",
  mixed: "#6B7280",
};

const SCAM_PALETTE: Record<string, string> = {
  digital_arrest: "#B23A46",
  kyc_freeze: "#9A5A12",
  fake_govt_scheme: "#2F5FA8",
  investment_task: "#2E8073",
  electricity_disconnect: "#A85832",
  parcel_customs: "#7256A8",
  job_task: "#5B8A2E",
  lottery_prize: "#B07A12",
  upi_refund_qr: "#2E7C9A",
  aadhaar_pan_update: "#A84663",
  loan_app: "#6258A8",
  other: "#6B7280",
};

export interface ProbeState {
  neighbors: { id: string; sim: number }[];
  queryText: string;
}

export async function renderV1Collapse(
  container: HTMLElement,
  bundle: AppDataBundle,
  probe: ProbeState | null,
  onClearProbe: () => void,
  onNavigate?: (view: ViewId) => void,
): Promise<void> {
  container.innerHTML = `<p style="color:var(--fog);">Loading galaxy layout…</p>`;
  const { raw, centered } = await ensureLayouts(bundle);
  container.innerHTML = "";

  const header = document.createElement("div");
  header.innerHTML = `
    <h1 class="chapter-title" style="font-size:clamp(30px,4.5vw,48px);margin:4px 0 8px;">
      Language Collapse: from script corners to shared scam geometry
    </h1>
    <p class="prose-limit" style="color:var(--fog);margin:0 0 14px;font-family:var(--font-body);font-size:17px;">
      At α = 0, embeddings cluster by Unicode script. Subtracting each script's mean offset (α → 1) collapses the language cone so the same scam lands together across scripts.
    </p>
  `;

  const layoutGrid = document.createElement("div");
  layoutGrid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:18px;align-items:start;";

  // Left: Sticky Galaxy Canvas + Region Select Box (ref-06)
  const canvasBox = document.createElement("div");
  canvasBox.style.cssText = "border:1px solid var(--harbor-edge);background:#FAF7EF;padding:10px;position:relative;";

  const canvas = document.createElement("canvas");
  canvas.width = 760;
  canvas.height = 540;
  canvas.style.cssText = "width:100%;height:auto;display:block;cursor:crosshair;touch-action:none;";
  canvasBox.appendChild(canvas);

  const hoverBox = document.createElement("div");
  hoverBox.style.cssText = "margin-top:8px;font-size:13px;color:var(--fog);min-height:42px;border-top:1px solid var(--harbor-edge);padding-top:6px;";
  hoverBox.textContent = "Hover a point to inspect its advisory and pair siblings. Drag a box to select a region.";
  canvasBox.appendChild(hoverBox);

  // Right: Scrubber + Callouts + Selection list
  const sideCol = document.createElement("div");
  sideCol.style.cssText = "display:flex;flex-direction:column;gap:14px;";

  const scrubCard = document.createElement("div");
  scrubCard.style.cssText = "border:1px solid var(--harbor-edge);background:var(--harbor);padding:14px;";

  let alpha = bundle.evalData?.meta?.alpha ?? 0.75;
  const alphas = [0, 0.25, 0.5, 0.75, 1];
  const closestIdx = alphas.reduce((best, v, idx) => (Math.abs(v - alpha) < Math.abs(alphas[best] - alpha) ? idx : best), 0);

  const scrubber = createArcScrubber(
    alphas.map((v) => ({ value: v, label: String(v), caption: v === 0 ? "raw" : v === 1 ? "centered" : "" })),
    closestIdx,
    (_idx, node) => {
      alpha = node.value;
      animateAlphaTo(alpha);
    },
  );
  scrubCard.innerHTML = `<div class="italic-annot" style="font-size:17px;margin-bottom:4px;">Centering strength (α)</div>`;
  scrubCard.appendChild(scrubber);

  // Eval metrics from eval.json (comet-tail glyph + leader callout)
  const metricsCard = document.createElement("div");
  metricsCard.style.cssText = "border:1px solid var(--harbor-edge);background:var(--harbor);padding:14px;display:flex;flex-direction:column;gap:10px;";
  const pRaw = Number(bundle.evalData?.E4?.purity_at_10_raw ?? 0);
  const pCen = Number(bundle.evalData?.E4?.purity_at_10_centered ?? 0);
  const r5Raw = Number(bundle.evalData?.E1?.recall_at_5_raw ?? 0);
  const r5Cen = Number(bundle.evalData?.E1?.recall_at_5_centered ?? 0);

  metricsCard.appendChild(createCometGlyphSvg(pRaw, pCen, "Script purity@10 (lower = less script cone)", "#B23A46", "#1C2534"));
  metricsCard.appendChild(createCometGlyphSvg(r5Raw, r5Cen, "Cross-lingual Recall@5", "#9A5A12", "#1C2534"));
  metricsCard.appendChild(createLeaderCallout("Centered Recall@5", `${(r5Cen * 100).toFixed(1)}%`));

  const selCard = document.createElement("div");
  selCard.style.cssText = "border:1px solid var(--harbor-edge);background:rgba(255,253,248,0.92);padding:14px;font-size:13px;max-height:260px;overflow:auto;";
  selCard.innerHTML = `<div style="font-weight:600;margin-bottom:6px;">Region select (drag on galaxy)</div><div style="color:var(--fog);">No region selected yet. Drag a box with handles A–D over the galaxy to list points and their languages.</div>`;

  if (probe) {
    const probeNote = document.createElement("div");
    probeNote.style.cssText = "border:1px solid var(--lamp);background:rgba(154,90,18,0.08);padding:10px 12px;font-size:13px;";
    probeNote.innerHTML = `
      <div style="color:var(--lamp);font-weight:600;">Probe dot active from Check</div>
      <div style="color:var(--ink-night);margin:4px 0;">"${probe.queryText.slice(0, 90)}"</div>
    `;
    const clr = document.createElement("button");
    clr.type = "button";
    clr.textContent = "Clear probe";
    clr.style.cssText = "padding:4px 10px;background:transparent;color:var(--fog);border:1px solid var(--harbor-edge);cursor:pointer;font-size:12px;";
    clr.addEventListener("click", () => {
      onClearProbe();
      if (onNavigate) onNavigate("collapse");
    });
    probeNote.appendChild(clr);
    sideCol.appendChild(probeNote);
  }

  sideCol.append(scrubCard, metricsCard, selCard);
  layoutGrid.append(canvasBox, sideCol);
  container.append(header, layoutGrid);

  // Build point arrays aligned to corpus
  const cenMap = new Map<string, [number, number]>();
  centered.ids.forEach((id, i) => cenMap.set(id, centered.xy[i]));

  const pts = raw.ids.map((id, i) => {
    const item = bundle.corpusById.get(id);
    const rxy = raw.xy[i];
    const cxy = cenMap.get(id) ?? rxy;
    return {
      id,
      item,
      rx: rxy[0],
      ry: rxy[1],
      cx: cxy[0],
      cy: cxy[1],
      scriptColor: SCRIPT_PALETTE[item?.script ?? "latin"] ?? "#5E6875",
      scamColor: SCAM_PALETTE[item?.scam_type ?? "other"] ?? "#6B7280",
    };
  });

  // Compute probe position from k=5 centered neighbors (SPEC §8)
  let probeXY: [number, number] | null = null;
  if (probe && probe.neighbors.length > 0) {
    let wSum = 0, px = 0, py = 0;
    probe.neighbors.slice(0, 5).forEach((nb) => {
      const xy = cenMap.get(nb.id);
      if (xy) {
        const w = Math.max(0.01, nb.sim);
        px += w * xy[0];
        py += w * xy[1];
        wSum += w;
      }
    });
    if (wSum > 0) probeXY = [px / wSum, py / wSum];
  }

  let displayAlpha = alpha;
  let hoveredIdx = -1;
  let dragRect: { x0: number; y0: number; x1: number; y1: number } | null = null;
  let dragging = false;

  const toCanvas = (nx: number, ny: number): [number, number] => [
    ((nx + 1) * 0.5) * (canvas.width - 48) + 24,
    ((1 - ny) * 0.5) * (canvas.height - 48) + 24,
  ];

  const ctx = canvas.getContext("2d");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function draw(): void {
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const t = displayAlpha;
    const hoveredItem = hoveredIdx >= 0 ? pts[hoveredIdx].item : undefined;

    // Draw points
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      const nx = p.rx + (p.cx - p.rx) * t;
      const ny = p.ry + (p.cy - p.ry) * t;
      const [px, py] = toCanvas(nx, ny);

      const isSib = Boolean(hoveredItem?.pair_id && p.item?.pair_id === hoveredItem.pair_id);
      ctx.beginPath();
      ctx.arc(px, py, i === hoveredIdx ? 5.5 : isSib ? 4.2 : 2.3, 0, Math.PI * 2);
      ctx.fillStyle = t < 0.5 ? p.scriptColor : p.scamColor;
      ctx.globalAlpha = hoveredIdx >= 0 && !isSib && i !== hoveredIdx ? 0.38 : 0.86;
      ctx.fill();

      if (isSib && i !== hoveredIdx && hoveredIdx >= 0) {
        const hp = pts[hoveredIdx];
        const hnx = hp.rx + (hp.cx - hp.rx) * t;
        const hny = hp.ry + (hp.cy - hp.ry) * t;
        const [hx, hy] = toCanvas(hnx, hny);
        ctx.save();
        ctx.setLineDash([3, 4]);
        ctx.strokeStyle = "#9A5A12";
        ctx.lineWidth = 1.1;
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(px, py);
        ctx.stroke();
        ctx.restore();
      }
    }
    ctx.globalAlpha = 1;

    // Draw Probe Dot from V2
    if (probeXY) {
      const [gx, gy] = toCanvas(probeXY[0], probeXY[1]);
      ctx.beginPath();
      ctx.arc(gx, gy, 11, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(154,90,18,0.12)";
      ctx.fill();
      ctx.beginPath();
      ctx.arc(gx, gy, 5, 0, Math.PI * 2);
      ctx.fillStyle = "#9A5A12";
      ctx.strokeStyle = "#B23A46";
      ctx.lineWidth = 2;
      ctx.fill();
      ctx.stroke();
    }

    // Draw Region Selection Box with lettered handles A, B, C, D (ref-06)
    if (dragRect) {
      const x = Math.min(dragRect.x0, dragRect.x1);
      const y = Math.min(dragRect.y0, dragRect.y1);
      const w = Math.abs(dragRect.x1 - dragRect.x0);
      const h = Math.abs(dragRect.y1 - dragRect.y0);
      ctx.strokeStyle = "#2F5FA8";
      ctx.lineWidth = 1.2;
      ctx.strokeRect(x, y, w, h);
      const corners: [number, number, string][] = [
        [x, y, "A"],
        [x + w, y, "B"],
        [x + w, y + h, "C"],
        [x, y + h, "D"],
      ];
      corners.forEach(([cx, cy, ch]) => {
        ctx.beginPath();
        ctx.arc(cx, cy, 8, 0, Math.PI * 2);
        ctx.fillStyle = "#FFFDF8";
        ctx.fill();
        ctx.strokeStyle = "#2F5FA8";
        ctx.stroke();
        ctx.fillStyle = "#1C2534";
        ctx.font = "10px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(ch, cx, cy + 0.5);
      });
    }
  }

  let animId = 0;
  function animateAlphaTo(target: number): void {
    cancelAnimationFrame(animId);
    if (reducedMotion) {
      displayAlpha = target;
      draw();
      return;
    }
    const start = displayAlpha;
    const t0 = performance.now();
    const dur = 480;
    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / dur);
      const eased = 1 - Math.pow(1 - p, 3);
      displayAlpha = start + (target - start) * eased;
      draw();
      if (p < 1) animId = requestAnimationFrame(step);
    };
    animId = requestAnimationFrame(step);
  }

  const getCoords = (ev: PointerEvent): [number, number] => {
    const rect = canvas.getBoundingClientRect();
    return [
      ((ev.clientX - rect.left) / rect.width) * canvas.width,
      ((ev.clientY - rect.top) / rect.height) * canvas.height,
    ];
  };

  canvas.addEventListener("pointerdown", (ev) => {
    const [x, y] = getCoords(ev);
    dragging = true;
    dragRect = { x0: x, y0: y, x1: x, y1: y };
    draw();
  });

  canvas.addEventListener("pointermove", (ev) => {
    const [mx, my] = getCoords(ev);
    if (dragging && dragRect) {
      dragRect.x1 = mx;
      dragRect.y1 = my;
      draw();
      return;
    }
    // Nearest point hit test
    let best = -1, bestD2 = 160;
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      const [px, py] = toCanvas(p.rx + (p.cx - p.rx) * displayAlpha, p.ry + (p.cy - p.ry) * displayAlpha);
      const d2 = (px - mx) ** 2 + (py - my) ** 2;
      if (d2 < bestD2) {
        bestD2 = d2;
        best = i;
      }
    }
    if (best !== hoveredIdx) {
      hoveredIdx = best;
      const item = best >= 0 ? pts[best].item : undefined;
      if (item) {
        hoverBox.innerHTML = `<strong style="color:var(--lamp);">${bundle.langNames[item.lang]?.en ?? item.lang}</strong> · ${item.source} · ${labelScamType(item.scam_type)}<br>${item.text.slice(0, 140)}`;
      } else {
        hoverBox.textContent = "Hover a point to inspect its advisory and pair siblings. Drag a box to select a region.";
      }
      draw();
    }
  });

  canvas.addEventListener("pointerup", () => {
    if (!dragging || !dragRect) return;
    dragging = false;
    const minX = Math.min(dragRect.x0, dragRect.x1);
    const maxX = Math.max(dragRect.x0, dragRect.x1);
    const minY = Math.min(dragRect.y0, dragRect.y1);
    const maxY = Math.max(dragRect.y0, dragRect.y1);
    if (maxX - minX < 10 && maxY - minY < 10) {
      dragRect = null;
      draw();
      return;
    }
    const picked: CorpusItem[] = [];
    const langs = new Set<string>();
    for (const p of pts) {
      const [px, py] = toCanvas(p.rx + (p.cx - p.rx) * displayAlpha, p.ry + (p.cy - p.ry) * displayAlpha);
      if (px >= minX && px <= maxX && py >= minY && py <= maxY && p.item) {
        picked.push(p.item);
        langs.add(p.item.lang);
      }
    }
    selCard.innerHTML = `
      <div style="font-weight:600;margin-bottom:6px;">Selected ${picked.length} items across ${langs.size} languages</div>
      <div style="color:var(--lamp);font-size:12px;margin-bottom:8px;">Languages: ${[...langs].map((l) => bundle.langNames[l]?.en ?? l).join(", ") || "none"}</div>
      ${picked
        .slice(0, 12)
        .map((it) => `<div style="padding:5px 0;border-top:1px solid var(--harbor-edge);"><strong>${it.lang}</strong> · ${it.text.slice(0, 95)}</div>`)
        .join("")}
    `;
    draw();
  });

  draw();
}
