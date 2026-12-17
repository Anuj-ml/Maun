import { createCometGlyphSvg, createLeaderCallout } from "../components/LeaderCallout";
import { createTornEdgeSvg } from "../components/TornEdge";
import type { AppDataBundle } from "../lib/data";
import { clusterChipLabel, rankFeaturedClusters } from "../lib/script";

export function renderV5Proof(container: HTMLElement, bundle: AppDataBundle): void {
  container.innerHTML = "";

  const ev = bundle.evalData ?? {};
  const e1 = ev.E1 ?? {};
  const e2 = ev.E2 ?? {};
  const e3 = ev.E3 ?? {};
  const e4 = ev.E4 ?? {};
  const e6 = ev.E6 ?? {};
  const e8 = ev.E8 ?? {};

  const topNight = document.createElement("div");
  topNight.style.cssText = "padding:6px 0 0;";
  topNight.innerHTML = `
    <h1 class="chapter-title" style="font-size:clamp(32px,5vw,52px);margin:4px 0 6px;">
      Proof: geometry, honest evaluations, and model-call ledger
    </h1>
    <p class="prose-limit" style="color:var(--fog);margin:0 0 12px;font-family:var(--font-body);font-size:17px;">
      Every number below is read directly from <code>eval.json</code>, <code>ledger.json</code>, and <code>corpus.json</code>. Param 2 Embedding is the only AI model anywhere in Maun.
    </p>
  `;

  const torn = createTornEdgeSvg("#0A1026", "#F5F2E9");

  // Light editorial Paper World (ref-12)
  const paper = document.createElement("div");
  paper.style.cssText = "background:var(--paper-proof);color:var(--ink);padding:24px 20px 32px;border-radius:0 0 2px 2px;";

  // 1. Headline metrics row
  const metricsRow = document.createElement("div");
  metricsRow.style.cssText = "display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;margin-bottom:24px;padding-bottom:18px;border-bottom:1px solid var(--rule-paper);";

  const c1 = document.createElement("div");
  c1.appendChild(createLeaderCallout(`E1 Recall@5 (n=${e1.n ?? 0})`, `${((e1.recall_at_5_centered ?? 0) * 100).toFixed(1)}%`, "#B8681C"));
  c1.appendChild(createCometGlyphSvg(Number(e1.recall_at_5_raw ?? 0), Number(e1.recall_at_5_centered ?? 0), "Raw → centered", "#B8681C", "#191B22"));

  const c2 = document.createElement("div");
  c2.appendChild(createLeaderCallout(`E4 Purity@10 (n=${e4.n ?? 0})`, `${((e4.purity_at_10_centered ?? 0) * 100).toFixed(1)}%`, "#B8681C"));
  c2.appendChild(createCometGlyphSvg(Number(e4.purity_at_10_raw ?? 0), Number(e4.purity_at_10_centered ?? 0), "Script cone collapse", "#B8681C", "#191B22"));

  const c3 = document.createElement("div");
  c3.appendChild(createLeaderCallout(`E3 Scam AUROC (n=${e3.n ?? 0})`, `${Number(e3.auroc_knn ?? 0).toFixed(3)}`, "#B8681C"));
  const e3Sub = document.createElement("div");
  e3Sub.style.cssText = "font-size:13px;color:var(--ink-muted);margin-top:6px;";
  e3Sub.textContent = `Centroid: ${Number(e3.auroc_centroid ?? 0).toFixed(3)}${e3.auroc_instruction != null ? ` · Instruction: ${Number(e3.auroc_instruction).toFixed(3)}` : ""} · FPR@TPR0.9: ${Number(e3.fpr_at_tpr90 ?? 0).toFixed(3)}`;
  c3.appendChild(e3Sub);

  const c4 = document.createElement("div");
  c4.appendChild(createLeaderCallout(`E2 Precision @ τ_hi`, `${((e2.precision ?? 0) * 100).toFixed(1)}%`, "#B8681C"));
  const e2Sub = document.createElement("div");
  e2Sub.style.cssText = "font-size:13px;color:var(--ink-muted);margin-top:6px;";
  e2Sub.textContent = `Coverage: ${((e2.coverage ?? 0) * 100).toFixed(1)}% · τ_hi=${e2.tau_hi ?? "—"}, τ_lo=${e2.tau_lo ?? "—"} (n=${e2.n ?? 0})`;
  c4.appendChild(e2Sub);

  metricsRow.append(c1, c2, c3, c4);

  // 2. Bubble Matrix: Language x Scam Type (ref-04: size = reports, intensity = warnings)
  const bubbleSection = document.createElement("section");
  bubbleSection.style.cssText = "margin-bottom:26px;padding-bottom:18px;border-bottom:1px solid var(--rule-paper);overflow-x:auto;";
  bubbleSection.innerHTML = `
    <h2 class="chapter-title" style="font-size:26px;margin:0 0 4px;">Language × scam type bubble matrix</h2>
    <p style="font-size:14px;color:var(--ink-muted);margin:0 0 10px;">Bubble size encodes news reports; fill intensity encodes indexed warnings (ref-04).</p>
  `;

  const langs = bundle.gapMatrix.languages.slice(0, 14);
  const clusters = rankFeaturedClusters(bundle.clusters, bundle.gapMatrix).slice(0, 8);
  const cellLookup = new Map<string, { w: number; r: number }>();
  bundle.gapMatrix.cells.forEach((c) => cellLookup.set(`${c.cluster_id}|${c.lang}`, { w: c.warnings, r: c.reports }));

  const ns = "http://www.w3.org/2000/svg";
  const bSvg = document.createElementNS(ns, "svg");
  const bw = 245 + langs.length * 46;
  const bh = 60 + clusters.length * 36;
  bSvg.setAttribute("viewBox", `0 0 ${bw} ${bh}`);
  bSvg.style.cssText = `width:100%;max-width:880px;min-width:${Math.min(bw, 560)}px;height:auto;`;

  langs.forEach((lg, li) => {
    const t = document.createElementNS(ns, "text");
    t.setAttribute("x", String(245 + li * 46));
    t.setAttribute("y", "22");
    t.setAttribute("text-anchor", "middle");
    t.setAttribute("font-size", "11");
    t.setAttribute("fill", "#191B22");
    t.textContent = bundle.langNames[lg]?.short ?? lg.toUpperCase();
    bSvg.appendChild(t);
  });

  clusters.forEach((cl, ci) => {
    const cy = 48 + ci * 36;
    const lbl = document.createElementNS(ns, "text");
    lbl.setAttribute("x", "8");
    lbl.setAttribute("y", String(cy + 4));
    lbl.setAttribute("font-size", "12");
    lbl.setAttribute("fill", "#191B22");
    lbl.textContent = clusterChipLabel(cl, bundle.gapMatrix, clusters).slice(0, 34);
    bSvg.appendChild(lbl);

    langs.forEach((lg, li) => {
      const cx = 245 + li * 46;
      const counts = cellLookup.get(`${cl.cluster_id}|${lg}`) ?? { w: 0, r: 0 };
      const radius = counts.r > 0 ? Math.min(14, 5 + Math.sqrt(counts.r) * 2.5) : counts.w > 0 ? 4.5 : 2;
      const fill = counts.w > 0 ? "#B8681C" : counts.r > 0 ? "#E0457B" : "#191B22";
      const opacity = counts.w > 0 ? Math.min(0.95, 0.35 + counts.w * 0.15) : counts.r > 0 ? 0.78 : 0.14;
      const dot = document.createElementNS(ns, "circle");
      dot.setAttribute("cx", String(cx));
      dot.setAttribute("cy", String(cy));
      dot.setAttribute("r", String(radius));
      dot.setAttribute("fill", fill);
      dot.setAttribute("fill-opacity", String(opacity));
      bSvg.appendChild(dot);
    });
  });
  bubbleSection.appendChild(bSvg);

  // 3. API-call ledger table (ledger.json)
  const ledgerSection = document.createElement("section");
  ledgerSection.style.cssText = "margin-bottom:26px;padding-bottom:18px;border-bottom:1px solid var(--rule-paper);overflow-x:auto;";
  const ledgerRows = bundle.ledger.by_purpose ?? [];
  ledgerSection.innerHTML = `
    <h2 class="chapter-title" style="font-size:26px;margin:0 0 6px;">Model-call ledger (Param 2 Embedding only)</h2>
    <p style="font-size:14px;color:var(--ink-muted);margin:0 0 10px;">
      Total API calls: <strong class="tabular">${bundle.ledger.total_calls}</strong> · Total texts embedded: <strong class="tabular">${bundle.ledger.total_texts}</strong>
    </p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;" class="tabular">
      <thead>
        <tr style="border-bottom:1.5px solid #191B22;text-align:left;">
          <th style="padding:6px;">Purpose</th>
          <th style="padding:6px;text-align:right;">Calls</th>
          <th style="padding:6px;text-align:right;">Texts</th>
          <th style="padding:6px;text-align:right;">Dims</th>
          <th style="padding:6px;">Instruction</th>
        </tr>
      </thead>
      <tbody>
        ${
          ledgerRows.length
            ? ledgerRows
                .map(
                  (r) => `<tr style="border-bottom:1px solid var(--rule-paper);">
                    <td style="padding:6px;"><code>${r.purpose}</code></td>
                    <td style="padding:6px;text-align:right;">${r.n_calls}</td>
                    <td style="padding:6px;text-align:right;">${r.n_texts}</td>
                    <td style="padding:6px;text-align:right;">${r.dims}</td>
                    <td style="padding:6px;">${r.instruction ?? "—"}</td>
                  </tr>`,
                )
                .join("")
            : `<tr><td colspan="5" style="padding:8px;color:var(--ink-muted);">No live Param 2 API calls recorded in ledger yet.</td></tr>`
        }
      </tbody>
    </table>
  `;

  // 4. Corpus coverage table computed live from corpus.json
  const covSection = document.createElement("section");
  covSection.style.cssText = "margin-bottom:24px;overflow-x:auto;";
  const covCounts = new Map<string, { w: number; s: number; l: number; r: number }>();
  bundle.corpus.forEach((it) => {
    const c = covCounts.get(it.lang) ?? { w: 0, s: 0, l: 0, r: 0 };
    if (it.type === "warning") c.w++;
    else if (it.type === "scam_exemplar") c.s++;
    else if (it.type === "legit_exemplar") c.l++;
    else if (it.type === "report") c.r++;
    covCounts.set(it.lang, c);
  });

  covSection.innerHTML = `
    <h2 class="chapter-title" style="font-size:26px;margin:0 0 6px;">Corpus coverage (${bundle.corpus.length} items)</h2>
    <table style="width:100%;border-collapse:collapse;font-size:13px;" class="tabular">
      <thead>
        <tr style="border-bottom:1.5px solid #191B22;text-align:left;">
          <th style="padding:5px;">Language</th>
          <th style="padding:5px;text-align:right;">Warnings</th>
          <th style="padding:5px;text-align:right;">Scam exemplars</th>
          <th style="padding:5px;text-align:right;">Legit exemplars</th>
          <th style="padding:5px;text-align:right;">Reports</th>
        </tr>
      </thead>
      <tbody>
        ${Object.entries(bundle.langNames)
          .map(([code, meta]) => {
            const c = covCounts.get(code) ?? { w: 0, s: 0, l: 0, r: 0 };
            if (c.w + c.s + c.l + c.r === 0) return "";
            return `<tr style="border-bottom:1px solid var(--rule-paper);">
              <td style="padding:5px;">${meta.en} (${meta.native})</td>
              <td style="padding:5px;text-align:right;">${c.w}</td>
              <td style="padding:5px;text-align:right;">${c.s}</td>
              <td style="padding:5px;text-align:right;">${c.l}</td>
              <td style="padding:5px;text-align:right;">${c.r}</td>
            </tr>`;
          })
          .join("")}
      </tbody>
    </table>
  `;

  // 5. Limitations & Credits
  const limSection = document.createElement("section");
  limSection.style.cssText = "padding-top:16px;border-top:1px solid var(--rule-paper);font-size:14px;color:var(--ink-muted);";
  limSection.innerHTML = `
    <h2 class="chapter-title" style="font-size:24px;color:var(--ink);margin:0 0 6px;">Limitations & human audits</h2>
    <ul style="margin:6px 0 0;padding-left:18px;max-width:68ch;">
      <li>Languages without public fact-check or RSS feeds in our index remain explicitly marked <em>no data</em> — never padded.</li>
      <li>Headline gap speaker counts are index-based estimates over Census 2011 L1 mother-tongue figures; state map colours reflect dominant language only.</li>
      <li>Constructed items (romanized ITRANS slice n=${e8.n_romanized_constructed ?? 0}, sample WhatsApp export E6 n=${e6.n ?? 0}) are labeled and reported separately.</li>
      <li>Human verification tasks E5 (40 gap cells, status: ${ev.E5?.status ?? "pending"}) and E7 (100 sentences, status: ${ev.E7?.status ?? "pending"}) are queued in <code>docs/HUMAN.md</code>.</li>
      <li>Sources credited in <code>CREDITS.md</code>: Fact Crescendo, Newschecker, Vishvas News, Factly, RBI, CERT-In, DoT Sanchar Saathi, Google News RSS, BBC Indian RSS, Dharitri, OneIndia Kannada, Census of India 2011.</li>
    </ul>
  `;

  // Optional Matryoshka dims sweep (only rendered if present in eval.json)
  const dimsSweep = Array.isArray(e1.dims_sweep) ? e1.dims_sweep : [];
  let matSection: HTMLElement | null = null;
  if (dimsSweep.length > 0) {
    matSection = document.createElement("section");
    matSection.style.cssText = "margin-bottom:24px;padding-bottom:16px;border-bottom:1px solid var(--rule-paper);";
    matSection.innerHTML = `
      <h2 class="chapter-title" style="font-size:24px;margin:0 0 6px;">Matryoshka dimension sweep (E1)</h2>
      <table style="width:100%;max-width:520px;border-collapse:collapse;font-size:13px;" class="tabular">
        <thead><tr style="border-bottom:1.5px solid #191B22;text-align:left;"><th style="padding:5px;">Dims</th><th style="padding:5px;text-align:right;">Recall@5</th><th style="padding:5px;text-align:right;">MRR</th><th style="padding:5px;text-align:right;">FP16 size (MB)</th></tr></thead>
        <tbody>
          ${dimsSweep.map((r: any) => `<tr style="border-bottom:1px solid var(--rule-paper);"><td style="padding:5px;">${r.dims}</td><td style="padding:5px;text-align:right;">${(r.recall_at_5 * 100).toFixed(1)}%</td><td style="padding:5px;text-align:right;">${Number(r.mrr).toFixed(3)}</td><td style="padding:5px;text-align:right;">${r.payload_mb_fp16}</td></tr>`).join("")}
        </tbody>
      </table>
    `;
  }

  paper.append(metricsRow);
  if (matSection) paper.append(matSection);
  paper.append(bubbleSection, ledgerSection, covSection, limSection);
  container.append(topNight, torn, paper);
}
