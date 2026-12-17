const RANGES: [number, number, string][] = [
  [0x0900, 0x097f, "devanagari"],
  [0x0980, 0x09ff, "bengali"],
  [0x0a00, 0x0a7f, "gurmukhi"],
  [0x0a80, 0x0aff, "gujarati"],
  [0x0b00, 0x0b7f, "odia"],
  [0x0b80, 0x0bff, "tamil"],
  [0x0c00, 0x0c7f, "telugu"],
  [0x0c80, 0x0cff, "kannada"],
  [0x0d00, 0x0d7f, "malayalam"],
  [0x0600, 0x06ff, "arabic"],
  [0x1c50, 0x1c7f, "olchiki"],
  [0xabc0, 0xabff, "meeteimayek"],
];

export function scriptOf(text: string): string {
  const counts: Record<string, number> = {};
  for (const ch of text) {
    const cp = ch.codePointAt(0) ?? 0;
    let bucket: string | null = null;
    if ((cp >= 0x41 && cp <= 0x5a) || (cp >= 0x61 && cp <= 0x7a)) {
      bucket = "latin";
    } else {
      for (const [lo, hi, name] of RANGES) {
        if (cp >= lo && cp <= hi) {
          bucket = name;
          break;
        }
      }
    }
    if (bucket) counts[bucket] = (counts[bucket] ?? 0) + 1;
  }
  const entries = Object.entries(counts);
  if (!entries.length) return "latin";
  entries.sort((a, b) => b[1] - a[1]);
  const total = entries.reduce((acc, e) => acc + e[1], 0);
  if (entries.length > 1 && entries[0][1] / total < 0.65) return "mixed";
  return entries[0][0];
}

export const SCAM_LABELS: Record<string, string> = {
  digital_arrest: "Digital arrest",
  kyc_freeze: "KYC account freeze",
  fake_govt_scheme: "Fake govt scheme",
  investment_task: "Investment / task scam",
  electricity_disconnect: "Electricity disconnect",
  parcel_customs: "Parcel / customs seizure",
  job_task: "Fake job / task",
  lottery_prize: "Lottery / prize hoax",
  sextortion: "Sextortion",
  upi_refund_qr: "UPI / QR refund",
  fake_customer_care: "Fake customer care",
  miracle_cure: "Miracle cure claim",
  loan_app: "Instant loan app",
  fake_challan_apk: "Fake challan / APK",
  aadhaar_pan_update: "Aadhaar / PAN update",
  other: "Other claim",
};

export function labelScamType(st: string | null | undefined): string {
  if (!st) return "Other claim";
  return SCAM_LABELS[st] ?? st.replace(/_/g, " ");
}

export function rankFeaturedClusters<
  T extends { cluster_id: string; scam_type: string; member_ids: string[]; by_lang: Record<string, { warnings?: number; reports?: number }> },
>(clusters: T[], gapMatrix: { cells: { cluster_id: string; status: string }[] }): T[] {
  const gapsByCid = new Map<string, number>();
  const warnsByCid = new Map<string, number>();
  for (const c of gapMatrix.cells) {
    if (c.status === "gap") gapsByCid.set(c.cluster_id, (gapsByCid.get(c.cluster_id) ?? 0) + 1);
    else if (c.status === "warned") warnsByCid.set(c.cluster_id, (warnsByCid.get(c.cluster_id) ?? 0) + 1);
  }
  return [...clusters].sort((a, b) => {
    const aNamed = a.scam_type !== "other" ? 1 : 0;
    const bNamed = b.scam_type !== "other" ? 1 : 0;
    if (aNamed !== bNamed) return bNamed - aNamed;
    const aGaps = gapsByCid.get(a.cluster_id) ?? 0;
    const bGaps = gapsByCid.get(b.cluster_id) ?? 0;
    if (aGaps !== bGaps) return bGaps - aGaps;
    const aWarns = warnsByCid.get(a.cluster_id) ?? 0;
    const bWarns = warnsByCid.get(b.cluster_id) ?? 0;
    if (aWarns !== bWarns) return bWarns - aWarns;
    return b.member_ids.length - a.member_ids.length;
  });
}

export function clusterChipLabel(
  cl: { cluster_id: string; scam_type: string; by_lang: Record<string, { warnings?: number; reports?: number }> },
  gapMatrix: { cells: { cluster_id: string; status: string }[] },
  siblings: { cluster_id: string; scam_type: string }[],
): string {
  const base = labelScamType(cl.scam_type);
  const gapCnt = gapMatrix.cells.filter((c) => c.cluster_id === cl.cluster_id && c.status === "gap").length;
  const dupCount = siblings.filter((s) => s.scam_type === cl.scam_type).length;
  if (gapCnt > 0) return `${base} · ${gapCnt} gap${gapCnt > 1 ? "s" : ""}`;
  if (dupCount > 1) return `${base} (${Object.keys(cl.by_lang).length} langs)`;
  return base;
}

export function formatIndianNumber(n: number): string {
  if (n >= 1e7) return `${(n / 1e7).toFixed(1)} crore`;
  if (n >= 1e5) return `${(n / 1e5).toFixed(1)} lakh`;
  return n.toLocaleString("en-IN");
}
