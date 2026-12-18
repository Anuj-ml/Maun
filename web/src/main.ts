import "@fontsource/barlow-condensed/600.css";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/cormorant-garamond/300.css";
import "@fontsource/cormorant-garamond/400.css";
import "@fontsource/cormorant-garamond/400-italic.css";
import "@fontsource/cormorant-garamond/600.css";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/newsreader/400.css";
import "@fontsource/newsreader/400-italic.css";
import "@fontsource/noto-naskh-arabic/400.css";
import "@fontsource/noto-sans-bengali/400.css";
import "@fontsource/noto-sans-devanagari/400.css";
import "@fontsource/noto-sans-gujarati/400.css";
import "@fontsource/noto-sans-gurmukhi/400.css";
import "@fontsource/noto-sans-kannada/400.css";
import "@fontsource/noto-sans-malayalam/400.css";
import "@fontsource/noto-sans-meetei-mayek/400.css";
import "@fontsource/noto-sans-ol-chiki/400.css";
import "@fontsource/noto-sans-oriya/400.css";
import "@fontsource/noto-sans-tamil/400.css";
import "@fontsource/noto-sans-telugu/400.css";

import "./styles/tokens.css";
import "./styles/base.css";

import { loadInitialData, type AppDataBundle } from "./lib/data";
import type { ViewId } from "./lib/types";
import { renderV0Map } from "./views/V0Map";
import { renderV1Collapse, type ProbeState } from "./views/V1Collapse";
import { renderV2Check } from "./views/V2Check";
import { renderV3Chat } from "./views/V3Chat";
import { renderV4Lineage } from "./views/V4Lineage";
import { renderV5Proof } from "./views/V5Proof";

const VIEWS: { id: ViewId; label: string }[] = [
  { id: "map", label: "Map" },
  { id: "collapse", label: "Collapse" },
  { id: "check", label: "Check" },
  { id: "chat", label: "Chat" },
  { id: "lineage", label: "Lineage" },
  { id: "proof", label: "Proof" },
];

async function boot(): Promise<void> {
  const root = document.getElementById("app");
  if (!root) return;

  root.innerHTML = `<div style="padding:32px;color:#5E6875;font-family:Inter,sans-serif;">Loading Maun index…</div>`;

  let bundle: AppDataBundle;
  try {
    bundle = await loadInitialData();
  } catch (err) {
    root.innerHTML = `<div style="padding:32px;color:#B23A46;">Failed to load Maun data: ${String(err)}</div>`;
    return;
  }

  let activeView: ViewId = (window.location.hash.replace("#", "") as ViewId) || "map";
  if (!VIEWS.some((v) => v.id === activeView)) activeView = "map";
  let probe: ProbeState | null = null;

  const shell = document.createElement("div");
  shell.className = "app-shell";

  const topBar = document.createElement("header");
  topBar.className = "top-bar";

  const brand = document.createElement("a");
  brand.href = "#map";
  brand.className = "brand";
  brand.innerHTML = `<span class="brand-mark" aria-hidden="true"></span><span>Maun</span>`;
  brand.addEventListener("click", (e) => {
    e.preventDefault();
    navigate("map");
  });

  const desktopTabs = document.createElement("nav");
  desktopTabs.className = "folder-tabs-desktop";
  desktopTabs.setAttribute("aria-label", "Primary views");

  const statusPill = document.createElement("div");
  statusPill.className = `status-pill${bundle.liveMode ? " live" : ""}`;
  statusPill.textContent = bundle.liveMode ? "Live Param 2" : "Demo snapshot";

  topBar.append(brand, desktopTabs, statusPill);

  const main = document.createElement("main");
  main.className = "view-main";

  const footer = document.createElement("footer");
  footer.className = "helpline-footer";
  footer.innerHTML = `
    <span>India National Cyber Crime Helpline: <strong>1930</strong> · <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer">cybercrime.gov.in</a></span>
    <span>Maun uses BharatGen Param 2 Embedding only — every result is a human-authored source.</span>
  `;

  const mobileNav = document.createElement("nav");
  mobileNav.className = "bottom-nav-mobile";
  mobileNav.setAttribute("aria-label", "Mobile navigation");

  shell.append(topBar, main, footer, mobileNav);
  root.innerHTML = "";
  root.appendChild(shell);

  function renderNav(): void {
    desktopTabs.innerHTML = "";
    mobileNav.innerHTML = "";
    VIEWS.forEach((v) => {
      const isActive = v.id === activeView;
      const dBtn = document.createElement("button");
      dBtn.type = "button";
      dBtn.className = `folder-tab${v.id === "map" || v.id === "collapse" || v.id === "lineage" ? " night-active" : ""}`;
      dBtn.textContent = v.label;
      if (isActive) dBtn.setAttribute("aria-current", "page");
      dBtn.addEventListener("click", () => navigate(v.id));
      desktopTabs.appendChild(dBtn);

      const mBtn = document.createElement("button");
      mBtn.type = "button";
      mBtn.textContent = v.label;
      if (isActive) mBtn.setAttribute("aria-current", "page");
      mBtn.addEventListener("click", () => navigate(v.id));
      mobileNav.appendChild(mBtn);
    });
  }

  async function renderView(): Promise<void> {
    renderNav();
    const showProbe = (neighbors: { id: string; sim: number }[], queryText: string) => {
      probe = { neighbors, queryText };
      navigate("collapse");
    };
    if (activeView === "map") {
      renderV0Map(main, bundle, navigate);
    } else if (activeView === "collapse") {
      await renderV1Collapse(main, bundle, probe, () => {
        probe = null;
      }, navigate);
    } else if (activeView === "check") {
      renderV2Check(main, bundle, showProbe);
    } else if (activeView === "chat") {
      renderV3Chat(main, bundle, showProbe);
    } else if (activeView === "lineage") {
      renderV4Lineage(main, bundle);
    } else {
      renderV5Proof(main, bundle);
    }
  }

  function navigate(next: ViewId): void {
    activeView = next;
    window.location.hash = next;
    void renderView();
  }

  window.addEventListener("hashchange", () => {
    const h = window.location.hash.replace("#", "") as ViewId;
    if (VIEWS.some((v) => v.id === h) && h !== activeView) {
      activeView = h;
      void renderView();
    }
  });

  await renderView();
}

void boot();
