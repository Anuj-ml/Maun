import type {
  ClusterItem,
  CorpusItem,
  GapMatrix,
  LangMeta,
  LangRegions,
  LayoutData,
  LedgerSummary,
  LineageCluster,
  SampleEntry,
} from "./types";

export interface AppDataBundle {
  corpus: CorpusItem[];
  corpusById: Map<string, CorpusItem>;
  clusters: ClusterItem[];
  gapMatrix: GapMatrix;
  lineage: LineageCluster[];
  samples: SampleEntry[];
  evalData: Record<string, any>;
  ledger: LedgerSummary;
  langNames: Record<string, LangMeta>;
  langRegions: LangRegions;
  speakers: Record<string, number>;
  indiaGeo: GeoJSON.FeatureCollection | null;
  layoutRaw: LayoutData | null;
  layoutCentered: LayoutData | null;
  sampleChatText: string;
  liveMode: boolean;
}

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Failed to fetch ${url}: ${res.status}`);
  return (await res.json()) as T;
}

export async function loadInitialData(): Promise<AppDataBundle> {
  const [
    corpus,
    clusters,
    gapMatrix,
    lineage,
    samples,
    evalData,
    ledger,
    langNames,
    langRegions,
    speakersObj,
    indiaGeo,
    sampleChatText,
  ] = await Promise.all([
    fetchJson<CorpusItem[]>("./data/corpus.json"),
    fetchJson<ClusterItem[]>("./data/clusters.json"),
    fetchJson<GapMatrix>("./data/gap_matrix.json"),
    fetchJson<LineageCluster[]>("./data/lineage.json"),
    fetchJson<SampleEntry[]>("./data/samples.json"),
    fetchJson<Record<string, any>>("./data/eval.json"),
    fetchJson<LedgerSummary>("./data/ledger.json"),
    fetchJson<Record<string, LangMeta>>("./data/static/lang_names.json"),
    fetchJson<LangRegions>("./data/static/lang_regions.json"),
    fetchJson<{ speakers: Record<string, number> }>("./data/static/speakers.json"),
    fetchJson<GeoJSON.FeatureCollection>("./data/india_states.json").catch(() => null),
    fetch("./data/sample_chat.txt")
      .then((r) => (r.ok ? r.text() : ""))
      .catch(() => ""),
  ]);

  let liveMode = false;
  try {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 1800);
    const hr = await fetch("./api/health", { signal: ctrl.signal });
    clearTimeout(timer);
    if (hr.ok) {
      const h = (await hr.json()) as { mode?: string };
      liveMode = h.mode === "live";
    }
  } catch {
    liveMode = false;
  }

  const corpusById = new Map<string, CorpusItem>();
  for (const item of corpus) corpusById.set(item.id, item);

  return {
    corpus,
    corpusById,
    clusters,
    gapMatrix,
    lineage,
    samples,
    evalData,
    ledger,
    langNames,
    langRegions,
    speakers: speakersObj.speakers,
    indiaGeo,
    layoutRaw: null,
    layoutCentered: null,
    sampleChatText,
    liveMode,
  };
}

export async function ensureLayouts(bundle: AppDataBundle): Promise<{ raw: LayoutData; centered: LayoutData }> {
  if (!bundle.layoutRaw || !bundle.layoutCentered) {
    const [raw, centered] = await Promise.all([
      fetchJson<LayoutData>("./data/layout_raw.json"),
      fetchJson<LayoutData>("./data/layout_centered.json"),
    ]);
    bundle.layoutRaw = raw;
    bundle.layoutCentered = centered;
  }
  return { raw: bundle.layoutRaw, centered: bundle.layoutCentered };
}
