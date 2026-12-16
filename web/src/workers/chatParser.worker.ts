const ANDROID_RE = /^(\d{1,2}\/\d{1,2}\/\d{2,4}),?\s+(\d{1,2}:\d{2}(?:\s?[APap][Mm])?)\s+-\s+([^:]+?):\s+(.*)$/;
const IOS_RE = /^\[(\d{1,2}\/\d{1,2}\/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?)\]\s+([^:]+?):\s+(.*)$/;
const SYSTEM_RE = /^(?:\d{1,2}\/\d{1,2}\/\d{2,4},?\s+\d{1,2}:\d{2}(?:\s?[APap][Mm])?\s+-\s+|\[\d{1,2}\/\d{1,2}\/\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?\]\s+)(.+)$/;

const PHONE_RE = /(?<!\d)(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){8,13}\d(?!\d)/g;
const EMAIL_RE = /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g;
const URL_RE = /https?:\/\/\S+|www\.\S+/i;

export interface ParsedChatMessage {
  ts: string;
  senderToken: string;
  cleanText: string;
  isCandidate: boolean;
}

function stripPii(text: string): string {
  return text
    .replace(EMAIL_RE, "[EMAIL]")
    .replace(PHONE_RE, "[PHONE]")
    .replace(/^\s*[^:\n]{1,40}:\s+/, "")
    .trim();
}

function isCandidateForward(text: string): boolean {
  if (text.length >= 60) return true;
  if (URL_RE.test(text)) return true;
  if (/\b\d{6,}\b/.test(text)) return true;
  if (/forward(?:ed)?(?:\s+many\s+times)?/i.test(text)) return true;
  return false;
}

export function parseChatExportLocal(rawText: string): ParsedChatMessage[] {
  const msgs: { ts: string; senderToken: string; text: string }[] = [];
  const senderMap = new Map<string, string>();
  const tok = (s: string) => {
    const key = s.trim();
    if (!senderMap.has(key)) senderMap.set(key, `Member_${senderMap.size + 1}`);
    return senderMap.get(key)!;
  };

  let cur: { ts: string; senderToken: string; text: string } | null = null;
  for (const rawLine of rawText.split(/\r?\n/)) {
    const line = rawLine.replace(/^\ufeff/, "");
    const m = ANDROID_RE.exec(line) ?? IOS_RE.exec(line);
    if (m) {
      if (cur) msgs.push(cur);
      cur = { ts: `${m[1]} ${m[2]}`.trim(), senderToken: tok(m[3]), text: m[4].trim() };
    } else if (SYSTEM_RE.test(line)) {
      if (cur) {
        msgs.push(cur);
        cur = null;
      }
    } else if (cur && line.trim()) {
      cur.text = `${cur.text} ${line.trim()}`.trim();
    }
  }
  if (cur) msgs.push(cur);

  return msgs
    .filter((m) => m.text && !["<Media omitted>", "image omitted", "video omitted", "This message was deleted"].includes(m.text))
    .map((m) => {
      const cleanText = stripPii(m.text);
      return {
        ts: m.ts,
        senderToken: m.senderToken,
        cleanText,
        isCandidate: isCandidateForward(cleanText),
      };
    });
}

self.onmessage = (ev: MessageEvent<{ rawText: string }>) => {
  const parsed = parseChatExportLocal(ev.data.rawText);
  self.postMessage(parsed);
};
