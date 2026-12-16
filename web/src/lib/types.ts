export type ItemType = "warning" | "report" | "scam_exemplar" | "legit_exemplar";

export interface CorpusItem {
  id: string;
  type: ItemType;
  lang: string;
  script: string;
  text: string;
  source: string;
  url: string;
  date: string | null;
  verdict: "false" | "misleading" | "true" | "advisory" | null;
  scam_type: string | null;
  pair_id: string | null;
  split: "dev" | "test";
  constructed: boolean;
  vec_idx: number;
}

export interface ClusterItem {
  cluster_id: string;
  scam_type: string;
  medoid_id: string;
  member_ids: string[];
  by_lang: Record<string, { warnings: number; reports: number; exemplars: number }>;
}

export interface GapCell {
  cluster_id: string;
  lang: string;
  warnings: number;
  reports: number;
  status: "warned" | "gap" | "nodata";
}

export interface GapMatrix {
  clusters: string[];
  languages: string[];
  cells: GapCell[];
  speakers: Record<string, number>;
}

export interface LayoutData {
  ids: string[];
  xy: [number, number][];
}

export interface LineageCluster {
  cluster_id: string;
  nodes: { id: string; date: string; lang: string }[];
  edges: { from: string; to: string; sim_delta: number }[];
  emerging: string[];
}

export interface CheckResult {
  snapshot_mode?: boolean;
  status: "match" | "weak" | "abstain";
  matches: { id: string; sim: number }[];
  pair_versions: string[];
  scam_scores: Record<string, number>;
  sentences: {
    text: string;
    start: number;
    end: number;
    score: number;
    type: string | null;
    advisory_id: string | null;
  }[];
  neighbors: { id: string; sim: number }[];
  message?: string;
}

export interface SampleEntry {
  id: string;
  label: string;
  text: string;
  script: string;
  result: CheckResult;
}

export interface LangMeta {
  en: string;
  native: string;
  script: string;
  short: string;
}

export interface LangRegions {
  state_dominant_lang: Record<string, string>;
  languages: Record<
    string,
    { states: string[]; has_dominant_state: boolean; family: string; hex_xy: [number, number] }
  >;
}

export interface LedgerSummary {
  total_calls: number;
  total_texts: number;
  by_purpose: { purpose: string; n_calls: number; n_texts: number; dims: number; instruction: string | null }[];
}

export type ViewId = "map" | "collapse" | "check" | "chat" | "lineage" | "proof";
