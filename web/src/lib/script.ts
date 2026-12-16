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

export function formatIndianNumber(n: number): string {
  if (n >= 1e7) return `${(n / 1e7).toFixed(1)} crore`;
  if (n >= 1e5) return `${(n / 1e5).toFixed(1)} lakh`;
  return n.toLocaleString("en-IN");
}
