import { renderEvidenceSheet } from "../components/EvidenceSheet";
import type { AppDataBundle } from "../lib/data";
import { scriptOf } from "../lib/script";
import type { CheckResult, SampleEntry } from "../lib/types";

export function renderV2Check(
  container: HTMLElement,
  bundle: AppDataBundle,
  onShowOnMap: (neighbors: { id: string; sim: number }[], queryText: string) => void,
): void {
  container.innerHTML = "";

  const header = document.createElement("div");
  header.innerHTML = `
    <h1 class="chapter-title" style="font-size:clamp(30px,4.5vw,46px);margin:4px 0 8px;">
      Check a forward in any Indian language
    </h1>
    <p class="prose-limit" style="color:var(--fog);margin:0 0 14px;font-family:var(--font-body);font-size:17px;">
      Every match is a human-authored warning with its similarity receipt and cross-script neighbors. Maun never generates advice.
    </p>
  `;

  const grid = document.createElement("div");
  grid.style.cssText = "display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:20px;align-items:start;";

  // Input card (Paper/Harbor split)
  const leftPanel = document.createElement("div");
  leftPanel.style.cssText = "border:1px solid var(--harbor-edge);background:var(--harbor);padding:16px;";

  const textarea = document.createElement("textarea");
  textarea.rows = 5;
  textarea.setAttribute("aria-label", "Paste a suspicious message or WhatsApp forward in any script");
  textarea.placeholder = bundle.liveMode
    ? "Paste a suspicious message or forward (Hindi, Tamil, Marathi, Bengali, Odia, English…)"
    : "Demo snapshot mode: live embedding is offline. Click any sample chip below to inspect a precomputed result.";
  textarea.disabled = !bundle.liveMode;
  textarea.style.cssText =
    "width:100%;padding:12px;background:#FFFDF8;color:var(--ink-night);border:1px solid var(--harbor-edge);font-family:var(--font-body);font-size:16px;resize:vertical;";

  const btnRow = document.createElement("div");
  btnRow.style.cssText = "display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:10px;";

  const checkBtn = document.createElement("button");
  checkBtn.type = "button";
  checkBtn.textContent = bundle.liveMode ? "Check forward" : "Live embedding offline";
  checkBtn.disabled = !bundle.liveMode;
  checkBtn.style.cssText = `
    min-height:44px;padding:10px 18px;font-weight:600;border:none;cursor:${bundle.liveMode ? "pointer" : "not-allowed"};
    background:${bundle.liveMode ? "var(--lamp)" : "#DDE2E8"};color:${bundle.liveMode ? "#FFFFFF" : "var(--fog)"};
  `;

  const clearBtn = document.createElement("button");
  clearBtn.type = "button";
  clearBtn.textContent = "Clear";
  clearBtn.style.cssText = "min-height:44px;padding:8px 14px;background:transparent;color:var(--fog);border:1px solid var(--harbor-edge);cursor:pointer;";

  btnRow.append(checkBtn, clearBtn);

  const sampleWrap = document.createElement("div");
  sampleWrap.style.cssText = "margin-top:14px;padding-top:12px;border-top:1px solid var(--harbor-edge);";
  sampleWrap.innerHTML = `<div style="font-size:13px;color:var(--fog);margin-bottom:8px;">Sample forwards (work offline in snapshot mode):</div>`;

  const chips = document.createElement("div");
  chips.style.cssText = "display:flex;flex-wrap:wrap;gap:6px;";

  const rightPanel = document.createElement("div");

  const renderEmpty = () => {
    rightPanel.innerHTML = `
      <div style="border:1px solid var(--harbor-edge);background:rgba(255,253,248,0.92);padding:22px;color:var(--fog);">
        <div class="italic-annot" style="font-size:24px;color:var(--ink-night);margin-bottom:6px;">Ready to inspect</div>
        <p style="margin:0;font-size:15px;">
          ${
            bundle.liveMode
              ? "Paste a forward on the left and press Check forward, or choose a sample chip."
              : "Live Param 2 embedding is off in this static snapshot. Choose any sample chip on the left to examine matched, weak, and abstain evidence sheets."
          }
        </p>
      </div>
    `;
  };

  const showSample = (smp: SampleEntry) => {
    textarea.value = smp.text;
    rightPanel.innerHTML = "";
    rightPanel.appendChild(
      renderEvidenceSheet({
        result: smp.result,
        queryText: smp.text,
        queryScript: smp.script,
        bundle,
        onShowOnMap,
      }),
    );
  };

  bundle.samples.forEach((smp) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.textContent = smp.label;
    chip.style.cssText =
      "min-height:40px;padding:6px 11px;background:#FFFDF8;color:var(--lamp);border:1px solid rgba(154,90,18,0.45);cursor:pointer;font-size:13px;text-align:left;";
    chip.addEventListener("click", () => showSample(smp));
    chips.appendChild(chip);
  });

  sampleWrap.appendChild(chips);
  leftPanel.append(textarea, btnRow, sampleWrap);

  if (!bundle.liveMode) {
    const snapNote = document.createElement("p");
    snapNote.style.cssText = "font-size:13px;color:var(--fog);margin:12px 0 0;";
    snapNote.textContent = "Demo snapshot mode: free-text embedding requires a live Param 2 API key on the server. Sample forwards above carry precomputed real-pipeline outputs.";
    leftPanel.appendChild(snapNote);
  }

  checkBtn.addEventListener("click", async () => {
    const text = textarea.value.trim();
    if (!text) return;
    rightPanel.innerHTML = `<div style="border:1px solid var(--harbor-edge);padding:22px;color:var(--lamp);">Checking message against verified warnings…</div>`;
    try {
      const resp = await fetch("/api/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const res = (await resp.json()) as CheckResult;
      rightPanel.innerHTML = "";
      rightPanel.appendChild(
        renderEvidenceSheet({
          result: res,
          queryText: text,
          queryScript: scriptOf(text),
          bundle,
          onShowOnMap,
        }),
      );
    } catch (err) {
      rightPanel.innerHTML = `
        <div style="border:1px solid var(--static);background:rgba(178,58,70,0.10);padding:16px;">
          <strong>Check could not reach the live API.</strong>
          <p style="margin:6px 0 0;font-size:14px;color:var(--fog);">Select one of the sample chips on the left to inspect precomputed results (${String(err)}).</p>
        </div>
      `;
    }
  });

  clearBtn.addEventListener("click", () => {
    textarea.value = "";
    renderEmpty();
  });

  grid.append(leftPanel, rightPanel);
  container.append(header, grid);

  if (bundle.samples.length > 0 && !bundle.liveMode) {
    showSample(bundle.samples[0]);
  } else {
    renderEmpty();
  }
}
