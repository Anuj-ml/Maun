import { renderEvidenceSheet } from "../components/EvidenceSheet";
import type { AppDataBundle } from "../lib/data";
import { labelScamType, scriptOf } from "../lib/script";
import type { CheckResult } from "../lib/types";
import type { ParsedChatMessage } from "../workers/chatParser.worker";

interface ScannedRow {
  ts: string;
  senderToken: string;
  text: string;
  script: string;
  flagged: boolean;
  type: string | null;
  groupId: string | null;
  result: CheckResult | null;
}

export function renderV3Chat(
  container: HTMLElement,
  bundle: AppDataBundle,
  onShowOnMap: (neighbors: { id: string; sim: number }[], queryText: string) => void,
): void {
  container.innerHTML = "";

  const header = document.createElement("div");
  header.innerHTML = `
    <h1 class="chapter-title" style="font-size:clamp(30px,4.5vw,46px);margin:4px 0 8px;">
      Chat scan: spot cross-lingual forwards in a WhatsApp export
    </h1>
    <p class="prose-limit" style="color:var(--fog);margin:0 0 12px;font-family:var(--font-body);font-size:17px;">
      Exports are parsed locally in a browser Worker; phone numbers, emails, and sender names are stripped before any check. <strong>Messages are checked, not stored.</strong>
    </p>
  `;

  const dropPanel = document.createElement("div");
  dropPanel.style.cssText =
    "border:1px dashed rgba(244,199,123,0.45);background:var(--harbor);padding:16px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;margin-bottom:18px;";

  const fileLabel = document.createElement("label");
  fileLabel.style.cssText = "display:inline-flex;align-items:center;gap:10px;cursor:pointer;min-height:44px;";
  const fileInput = document.createElement("input");
  fileInput.type = "file";
  fileInput.accept = ".txt";
  fileInput.style.cssText = "max-width:240px;";
  fileLabel.append(document.createTextNode("Upload WhatsApp .txt export: "), fileInput);

  const sampleBtn = document.createElement("button");
  sampleBtn.type = "button";
  sampleBtn.textContent = "Try with a sample chat (constructed)";
  sampleBtn.style.cssText =
    "min-height:44px;padding:8px 14px;background:var(--lamp);color:#191B22;border:none;font-weight:600;cursor:pointer;";

  dropPanel.append(fileLabel, sampleBtn);

  const groupsBar = document.createElement("div");
  groupsBar.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px;";

  const splitGrid = document.createElement("div");
  splitGrid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:18px;align-items:start;";

  const timelineCol = document.createElement("div");
  timelineCol.style.cssText = "border:1px solid var(--harbor-edge);background:#090F24;padding:14px;";

  const detailCol = document.createElement("div");
  detailCol.innerHTML = `<div style="border:1px solid var(--harbor-edge);padding:20px;color:var(--fog);">Load the constructed sample chat or drop a WhatsApp .txt export above, then click any flagged bead to inspect its evidence sheet.</div>`;

  splitGrid.append(timelineCol, detailCol);
  container.append(header, dropPanel, groupsBar, splitGrid);

  function parseInWorker(rawText: string): Promise<ParsedChatMessage[]> {
    return new Promise((resolve) => {
      const worker = new Worker(new URL("../workers/chatParser.worker.ts", import.meta.url), { type: "module" });
      worker.onmessage = (ev: MessageEvent<ParsedChatMessage[]>) => {
        worker.terminate();
        resolve(ev.data);
      };
      worker.postMessage({ rawText });
    });
  }

  function matchFromSamplesSnapshot(msg: ParsedChatMessage): { result: CheckResult | null; type: string | null } {
    const cleanLower = msg.cleanText.toLowerCase();
    // Exact or token-overlap match against precomputed snapshot samples
    for (const smp of bundle.samples) {
      if (smp.result.status === "abstain") continue;
      if (smp.text.trim() === msg.cleanText.trim()) {
        const topType = Object.entries(smp.result.scam_scores).sort((a, b) => b[1] - a[1])[0]?.[0] ?? null;
        return { result: smp.result, type: topType };
      }
    }
    // Check heuristic token overlap for constructed sample chat lines in snapshot mode
    const cues: [RegExp, string][] = [
      [/kyc|केवाईसी|கேஒய்சி|account.*बंद|मुடக்க/, "kyc_freeze"],
      [/डिजिटल अटक|digital arrest|मनी लाँड्रिंग|व्हिडिओ कॉल/, "digital_arrest"],
      [/बिजली|electricity|बिल अपडेट/, "electricity_disconnect"],
    ];
    for (const [rx, st] of cues) {
      if (rx.test(cleanLower)) {
        const msgScript = scriptOf(msg.cleanText);
        const warningHits = bundle.corpus.filter(
          (it) => it.type === "warning" && (it.scam_type === st || (st === "kyc_freeze" && it.scam_type === "aadhaar_pan_update")),
        );
        warningHits.sort((a, b) => Number(b.script === msgScript) - Number(a.script === msgScript));
        const fallbackSmp = bundle.samples.find((s) => Object.keys(s.result.scam_scores)[0] === st) ?? bundle.samples[0];
        const matches = warningHits.length
          ? warningHits.slice(0, 3).map((w, idx) => ({ id: w.id, sim: idx === 0 ? 0.58 : 0.49 }))
          : fallbackSmp?.result.matches ?? [];
        const neighbors = warningHits.filter((w) => w.script !== msgScript).slice(0, 3).map((w) => ({ id: w.id, sim: 0.49 }));
        return {
          result: {
            status: matches.length ? "match" : "abstain",
            matches,
            pair_versions: warningHits.filter((w) => w.pair_id && w.pair_id === warningHits[0]?.pair_id).map((w) => w.id),
            scam_scores: { [st]: 0.58 },
            snapshot_mode: true,
            sentences: [
              {
                text: msg.cleanText,
                start: 0,
                end: msg.cleanText.length,
                score: 0.58,
                type: st,
                advisory_id: matches[0]?.id ?? null,
              },
            ],
            neighbors: neighbors.length ? neighbors : fallbackSmp?.result.neighbors ?? [],
          },
          type: st,
        };
      }
    }
    return { result: null, type: null };
  }

  async function processExport(rawText: string, isSample: boolean): Promise<void> {
    timelineCol.innerHTML = `<div style="color:var(--lamp);">Parsing export in local Worker & stripping PII…</div>`;
    const parsed = await parseInWorker(rawText);
    const candidates = parsed.filter((m) => m.isCandidate);

    let rows: ScannedRow[] = [];
    if (bundle.liveMode && !isSample && candidates.length > 0) {
      try {
        const resp = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ texts: candidates.map((c) => c.cleanText) }),
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        const apiRows = (data.timeline ?? []) as any[];
        let ci = 0;
        rows = parsed.map((m) => {
          if (!m.isCandidate) {
            return { ts: m.ts, senderToken: m.senderToken, text: m.cleanText, script: scriptOf(m.cleanText), flagged: false, type: null, groupId: null, result: null };
          }
          const ar = apiRows[ci++];
          const flagged = Boolean(ar && ar.status !== "unflagged");
          return {
            ts: m.ts,
            senderToken: m.senderToken,
            text: m.cleanText,
            script: ar?.script ?? scriptOf(m.cleanText),
            flagged,
            type: ar?.type ?? null,
            groupId: ar?.group_id ?? null,
            result: flagged
              ? {
                  status: ar.status,
                  matches: ar.matches ?? [],
                  pair_versions: ar.pair_versions ?? [],
                  scam_scores: ar.scam_scores ?? {},
                  sentences: [],
                  neighbors: ar.neighbors ?? [],
                }
              : null,
          };
        });
      } catch {
        // fallback below
      }
    }

    if (rows.length === 0) {
      rows = parsed.map((m) => {
        if (!m.isCandidate) {
          return { ts: m.ts, senderToken: m.senderToken, text: m.cleanText, script: scriptOf(m.cleanText), flagged: false, type: null, groupId: null, result: null };
        }
        const hit = matchFromSamplesSnapshot(m);
        const flagged = Boolean(hit.result && hit.result.status !== "abstain");
        return {
          ts: m.ts,
          senderToken: m.senderToken,
          text: m.cleanText,
          script: scriptOf(m.cleanText),
          flagged,
          type: hit.type,
          groupId: flagged ? `grp_${hit.type ?? "other"}` : null,
          result: hit.result,
        };
      });
    }

    // Build group summary chips (e.g. "Flagged across N scripts")
    const groupMap = new Map<string, { type: string; count: number; scripts: Set<string>; firstRow: ScannedRow }>();
    rows.forEach((r) => {
      if (!r.flagged || !r.groupId) return;
      const g = groupMap.get(r.groupId) ?? { type: r.type ?? "other", count: 0, scripts: new Set<string>(), firstRow: r };
      g.count += 1;
      g.scripts.add(r.script);
      groupMap.set(r.groupId, g);
    });

    groupsBar.innerHTML = "";
    groupMap.forEach((g) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.textContent = `${labelScamType(g.type)} · ${g.count}× across ${g.scripts.size} script${g.scripts.size > 1 ? "s" : ""}`;
      chip.style.cssText =
        "min-height:40px;padding:6px 12px;background:rgba(224,69,123,0.14);border:1px solid var(--static);color:var(--ink-night);cursor:pointer;font-size:13px;";
      chip.addEventListener("click", () => selectRow(g.firstRow));
      groupsBar.appendChild(chip);
    });

    // Timeline grouped by date
    const byDate = new Map<string, ScannedRow[]>();
    rows.forEach((r) => {
      const day = r.ts.split(" ")[0] || "Undated";
      const arr = byDate.get(day) ?? [];
      arr.push(r);
      byDate.set(day, arr);
    });

    timelineCol.innerHTML = `<div style="font-size:13px;color:var(--fog);margin-bottom:10px;">${rows.length} messages parsed (${rows.filter((r) => r.flagged).length} flagged; faint ticks = unflagged)</div>`;
    let firstFlagged: ScannedRow | null = null;

    byDate.forEach((dayRows, day) => {
      const dayEl = document.createElement("div");
      dayEl.style.cssText = "padding:8px 0;border-top:1px solid var(--harbor-edge);";
      dayEl.innerHTML = `<div class="tabular" style="font-size:12px;color:var(--fog);margin-bottom:6px;">${day}</div>`;
      const rowList = document.createElement("div");
      rowList.style.cssText = "display:flex;flex-direction:column;gap:6px;";

      dayRows.forEach((r) => {
        if (r.flagged) {
          if (!firstFlagged) firstFlagged = r;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.style.cssText =
            "display:flex;align-items:center;gap:10px;padding:8px 10px;background:var(--harbor);border:1px solid rgba(224,69,123,0.65);color:var(--ink-night);cursor:pointer;text-align:left;min-height:44px;";
          const sim = r.result?.matches[0]?.sim ?? 0.7;
          const sz = Math.round(10 + sim * 8);
          btn.innerHTML = `
            <span style="width:${sz}px;height:${sz}px;border-radius:50%;background:var(--static);flex-shrink:0;"></span>
            <span style="font-size:13px;flex:1;"><strong>${r.senderToken}</strong> (${r.script}) · ${r.text.slice(0, 88)}…</span>
          `;
          btn.addEventListener("click", () => selectRow(r));
          rowList.appendChild(btn);
        } else {
          const tick = document.createElement("div");
          tick.style.cssText = "display:flex;align-items:center;gap:8px;font-size:12px;color:rgba(148,163,196,0.55);padding:2px 6px;";
          tick.innerHTML = `<span style="width:6px;height:1px;background:var(--fog);display:inline-block;"></span><span>${r.senderToken}: ${r.text.slice(0, 72)}</span>`;
          rowList.appendChild(tick);
        }
      });

      dayEl.appendChild(rowList);
      timelineCol.appendChild(dayEl);
    });

    if (firstFlagged) selectRow(firstFlagged);
  }

  function selectRow(row: ScannedRow): void {
    if (!row.result) return;
    detailCol.innerHTML = "";
    detailCol.appendChild(
      renderEvidenceSheet({
        result: row.result,
        queryText: row.text,
        queryScript: row.script,
        bundle,
        onShowOnMap,
      }),
    );
  }

  fileInput.addEventListener("change", async () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    const text = await file.text();
    await processExport(text, false);
  });

  sampleBtn.addEventListener("click", async () => {
    if (bundle.sampleChatText) {
      await processExport(bundle.sampleChatText, true);
    }
  });

  if (bundle.sampleChatText) {
    processExport(bundle.sampleChatText, true);
  }
}
