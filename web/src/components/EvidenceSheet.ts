import type { AppDataBundle } from "../lib/data";
import { labelScamType } from "../lib/script";
import type { CheckResult, CorpusItem } from "../lib/types";

export interface EvidenceSheetOptions {
  result: CheckResult;
  queryText: string;
  queryScript: string;
  bundle: AppDataBundle;
  tauHi?: number;
  tauLo?: number;
  onShowOnMap?: (neighbors: { id: string; sim: number }[], queryText: string) => void;
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function renderEvidenceSheet(opts: EvidenceSheetOptions): HTMLElement {
  const { result, queryText, queryScript, bundle, onShowOnMap } = opts;
  const tauHi = opts.tauHi ?? bundle.evalData?.E2?.tau_hi ?? 0.72;
  const tauLo = opts.tauLo ?? bundle.evalData?.E2?.tau_lo ?? 0.56;

  const desk = document.createElement("div");
  desk.className = "evidence-desk";

  // Resolve available versions (right-edge file tabs, ref-10)
  const versionItems: CorpusItem[] = result.pair_versions
    .map((id) => bundle.corpusById.get(id))
    .filter((x): x is CorpusItem => Boolean(x));

  const primaryMatchId = result.matches[0]?.id;
  const primaryItem = primaryMatchId ? bundle.corpusById.get(primaryMatchId) : undefined;
  if (primaryItem && !versionItems.some((v) => v.id === primaryItem.id)) {
    versionItems.unshift(primaryItem);
  }

  let activeVersion: CorpusItem | undefined =
    versionItems.find((v) => v.script === queryScript) ??
    versionItems.find((v) => v.lang === "hi" || v.lang === "en") ??
    versionItems[0];

  const sheet = document.createElement("div");
  sheet.className = "evidence-sheet paper-surface";

  const holes = document.createElement("div");
  holes.className = "punch-holes";
  holes.setAttribute("aria-hidden", "true");
  holes.innerHTML = "<span></span><span></span><span></span>";
  sheet.appendChild(holes);

  const tabsWrap = document.createElement("div");
  tabsWrap.className = "sheet-tabs-right";

  const bodyArea = document.createElement("div");
  sheet.append(tabsWrap, bodyArea);

  const renderBody = () => {
    const statusLabel =
      result.status === "match"
        ? "Matched"
        : result.status === "weak"
          ? "Possibly related"
          : "No known match";

    const topSim = result.matches[0]?.sim ?? 0;
    const isAbstain = result.status === "abstain" || !activeVersion;

    const topSignals = Object.entries(result.scam_scores || {})
      .sort((a, b) => b[1] - a[1])
      .slice(0, 3);

    const maxScore = topSignals[0]?.[1] ?? 0;
    const tauScam = bundle.evalData?.E3?.tau_scam ?? 0.08;
    const riskCrossed = maxScore >= tauScam;

    let advisoryHtml = "";
    if (isAbstain) {
      advisoryHtml = `
        <p style="font-size:17px;font-family:var(--font-body);margin:8px 0 12px;">
          No known warning matches this. That does not mean it is safe.
        </p>
        <p style="font-size:14px;color:var(--ink-muted);margin:0 0 10px;">
          If this message asks for money, OTPs, or urgent video verification, verify directly with the organisation or report it at
          <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer" style="color:var(--cobalt);font-weight:600;">cybercrime.gov.in</a> or call <strong>1930</strong>.
        </p>
      `;
    } else if (activeVersion) {
      const langMeta = bundle.langNames[activeVersion.lang];
      advisoryHtml = `
        <div style="display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;align-items:flex-start;">
          <div>
            <span style="font-size:12px;color:var(--ink-muted);">${escapeHtml(activeVersion.source)} · ${escapeHtml(langMeta?.en ?? activeVersion.lang)}${activeVersion.date ? ` · ${escapeHtml(activeVersion.date)}` : ""}</span>
          </div>
          <span class="stamp-seal ${result.status === "weak" ? "" : "static"}">${activeVersion.verdict ? escapeHtml(activeVersion.verdict) : "advisory"}</span>
        </div>
        <p style="font-family:var(--font-body);font-size:18px;line-height:1.45;margin:10px 0 12px;">
          ${escapeHtml(activeVersion.text)}
        </p>
        <div style="font-size:13px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;">
          <a href="${escapeHtml(activeVersion.url)}" target="_blank" rel="noopener noreferrer" style="color:var(--cobalt);font-weight:600;">Source link</a>
          ${activeVersion.pair_id ? `<span style="color:var(--ink-muted);">pair_id: ${escapeHtml(activeVersion.pair_id)}</span>` : ""}
          ${activeVersion.scam_type ? `<span style="color:var(--ink-muted);">Category: ${escapeHtml(labelScamType(activeVersion.scam_type))}</span>` : ""}
        </div>
      `;
    }

    // Torn receipt slip: similarity bar with tau_lo / tau_hi ticks (ref-10)
    const pct = Math.max(0, Math.min(100, topSim * 100));
    const loPct = Math.max(0, Math.min(100, tauLo * 100));
    const hiPct = Math.max(0, Math.min(100, tauHi * 100));

    const receiptHtml = `
      <div class="receipt-slip">
        <div style="display:flex;justify-content:space-between;align-items:baseline;gap:8px;">
          <span class="italic-annot" style="font-size:14px;">Similarity receipt</span>
          <strong class="tabular">${topSim.toFixed(3)}</strong>
        </div>
        <div style="position:relative;height:14px;background:rgba(25,27,34,0.12);margin:8px 0 6px;">
          <div style="height:100%;width:${pct.toFixed(1)}%;background:${isAbstain ? "#5e6472" : "var(--ink)"};"></div>
          <div title="Weak threshold ${tauLo.toFixed(2)}" style="position:absolute;left:${loPct}%;top:-3px;bottom:-3px;width:2px;background:var(--cobalt);"></div>
          <div title="Match threshold ${tauHi.toFixed(2)}" style="position:absolute;left:${hiPct}%;top:-3px;bottom:-3px;width:2px;background:#b8254d;"></div>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--ink-muted);" class="tabular">
          <span>0.00</span>
          <span>Related ≥ ${tauLo.toFixed(2)}</span>
          <span>Match ≥ ${tauHi.toFixed(2)}</span>
        </div>
      </div>
    `;

    // Pattern signals
    const signalsHtml = topSignals.length
      ? `
        <div style="margin-top:14px;padding-top:10px;border-top:1px solid var(--rule-paper);">
          <div style="font-size:13px;font-weight:600;margin-bottom:6px;color:${riskCrossed ? "#9e1c47" : "var(--ink)"};">
            Pattern signals ${riskCrossed ? "(elevated scam-pattern signal)" : "(no scam pattern threshold crossed; caveat applies)"}
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;">
            ${topSignals
              .map(
                ([st, sc]) => `
                <span class="tabular" style="padding:4px 9px;border:1px solid ${sc >= tauScam ? "#E0457B" : "var(--rule-paper)"};background:${sc >= tauScam ? "rgba(224,69,123,0.12)" : "transparent"};font-size:13px;">
                  ${escapeHtml(labelScamType(st))}: <strong>${sc >= 0 ? "+" : ""}${sc.toFixed(3)}</strong>
                </span>`,
              )
              .join("")}
          </div>
        </div>
      `
      : "";

    // Sentence manipulation heatmap
    let sentencesHtml = "";
    if (result.sentences && result.sentences.length > 0) {
      const itemsHtml = result.sentences
        .map((s) => {
          const isHot = s.type !== null && s.score > 0;
          const alpha = isHot ? Math.min(0.42, 0.14 + Math.max(0, s.score) * 1.1) : 0;
          const adv = s.advisory_id ? bundle.corpusById.get(s.advisory_id) : undefined;
          return `
            <div style="padding:7px 9px;margin-bottom:6px;border-left:3px solid ${isHot ? "#E0457B" : "rgba(25,27,34,0.18)"};background:${isHot ? `rgba(224,69,123,${alpha.toFixed(2)})` : "rgba(25,27,34,0.03)"};">
              <div style="font-family:var(--font-body);font-size:15px;">${escapeHtml(s.text)}</div>
              <div style="font-size:12px;color:var(--ink-muted);margin-top:2px;" class="tabular">
                Signal: ${s.score >= 0 ? "+" : ""}${s.score.toFixed(3)}
                ${s.type ? ` · ${escapeHtml(labelScamType(s.type))}` : " · below highlight threshold"}
                ${adv ? ` · nearest: ${escapeHtml(adv.source)}` : ""}
              </div>
            </div>
          `;
        })
        .join("");
      sentencesHtml = `
        <div style="margin-top:14px;padding-top:10px;border-top:1px solid var(--rule-paper);">
          <div style="font-size:13px;font-weight:600;margin-bottom:8px;">Sentence-level signals</div>
          ${itemsHtml}
        </div>
      `;
    }

    bodyArea.innerHTML = `
      <h2 class="status-stamp">${escapeHtml(statusLabel)}</h2>
      ${advisoryHtml}
      ${receiptHtml}
      ${signalsHtml}
      ${sentencesHtml}
    `;

    if (onShowOnMap && result.neighbors.length > 0) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = "Show query probe on Collapse map";
      btn.style.cssText =
        "margin-top:12px;padding:8px 14px;min-height:44px;background:var(--midnight);color:var(--lamp);border:1px solid var(--lamp);cursor:pointer;font-size:13px;font-weight:600;";
      btn.addEventListener("click", () => onShowOnMap(result.neighbors, queryText));
      bodyArea.appendChild(btn);
    }

    // Tabs on right edge
    tabsWrap.innerHTML = "";
    versionItems.slice(0, 7).forEach((ver) => {
      const tbtn = document.createElement("button");
      tbtn.type = "button";
      tbtn.className = `sheet-lang-tab${activeVersion?.id === ver.id ? " active" : ""}`;
      tbtn.textContent = bundle.langNames[ver.lang]?.short ?? ver.lang.toUpperCase();
      tbtn.title = bundle.langNames[ver.lang]?.en ?? ver.lang;
      tbtn.addEventListener("click", () => {
        activeVersion = ver;
        renderBody();
      });
      tabsWrap.appendChild(tbtn);
    });
  };

  renderBody();
  desk.appendChild(sheet);

  // Overlapping Excerpt Sheet with Filament Neighbors (ref-03 + ref-10)
  if (result.neighbors && result.neighbors.length > 0) {
    const ex = document.createElement("div");
    ex.className = "excerpt-sheet";
    ex.innerHTML = `<div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;">
      <span class="italic-annot" style="font-size:24px;">Why we think so</span>
      <span style="font-size:12px;color:var(--ink-muted);">Cross-script nearest neighbors</span>
    </div>`;

    const filWrap = document.createElement("div");
    filWrap.style.cssText = "display:grid;grid-template-columns:1fr;gap:10px;";

    const minSim = Math.min(...result.neighbors.map((n) => n.sim));
    const maxSim = Math.max(...result.neighbors.map((n) => n.sim));

    result.neighbors.forEach((nb, idx) => {
      const item = bundle.corpusById.get(nb.id);
      if (!item) return;
      const norm = maxSim > minSim ? (nb.sim - minSim) / (maxSim - minSim) : 1;
      const blurPx = ((1 - norm) * 1.1).toFixed(2);
      const opacity = (0.72 + norm * 0.28).toFixed(2);

      const card = document.createElement("div");
      card.style.cssText = `
        padding:10px 12px;
        background:rgba(255,255,255,0.58);
        border:1px solid ${idx === 0 ? "#E0457B" : "rgba(25,27,34,0.2)"};
        opacity:${opacity};
        filter:blur(${blurPx}px);
        transition:filter 0.2s ease, opacity 0.2s ease;
      `;
      card.addEventListener("mouseenter", () => {
        card.style.filter = "blur(0px)";
        card.style.opacity = "1";
      });
      card.innerHTML = `
        <div style="display:flex;justify-content:space-between;font-size:12px;color:var(--ink-muted);margin-bottom:4px;">
          <span>${escapeHtml(bundle.langNames[item.lang]?.en ?? item.lang)} (${escapeHtml(item.script)}) · ${escapeHtml(item.source)}</span>
          <strong class="tabular" style="color:var(--ink);">sim ${nb.sim.toFixed(3)}</strong>
        </div>
        <div style="font-family:var(--font-body);font-size:15px;">${escapeHtml(item.text)}</div>
      `;
      filWrap.appendChild(card);
    });

    // Small curved SVG filament header connecting query node -> neighbors (ref-03)
    const ns = "http://www.w3.org/2000/svg";
    const filSvg = document.createElementNS(ns, "svg");
    filSvg.setAttribute("viewBox", "0 0 420 44");
    filSvg.style.cssText = "width:100%;height:38px;display:block;margin-bottom:6px;";
    filSvg.innerHTML = `
      <circle cx="210" cy="8" r="4" fill="#191B22"/>
      <path d="M 210 8 C 210 28, 70 16, 65 40" fill="none" stroke="#191B22" stroke-opacity="0.45" stroke-width="1"/>
      <path d="M 210 8 C 210 26, 210 22, 210 40" fill="none" stroke="#E0457B" stroke-opacity="0.8" stroke-width="1.3"/>
      <path d="M 210 8 C 210 28, 350 16, 355 40" fill="none" stroke="#191B22" stroke-opacity="0.35" stroke-width="1"/>
    `;
    ex.append(filSvg, filWrap);
    desk.appendChild(ex);
  }

  return desk;
}
