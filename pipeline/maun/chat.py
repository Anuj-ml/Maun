"""WhatsApp chat export parser, PII stripper, candidate selector, and cross-lingual grouper."""
from __future__ import annotations

import hashlib
import re
from typing import Callable

import numpy as np

from pipeline.maun.center import apply_centering
from pipeline.maun.embed import embed
from pipeline.maun.match import WarningMatcher
from pipeline.maun.scam_score import ScamScorer
from pipeline.maun.script import script_of

# Matches Android ("10/11/26, 09:14 - Name: msg") and iOS ("[10/11/2026, 09:14:22 AM] Name: msg")
ANDROID_RE = re.compile(
    r"^(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?:\s?[APap][Mm])?)\s+-\s+([^:]+?):\s+(.*)$"
)
IOS_RE = re.compile(
    r"^\[(\d{1,2}/\d{1,2}/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?)\]\s+([^:]+?):\s+(.*)$"
)
SYSTEM_LINE_RE = re.compile(
    r"^(?:\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}(?:\s?[APap][Mm])?\s+-\s+|\[\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s?[APap][Mm])?\]\s+)(.+)$"
)

PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){8,13}\d(?!\d)")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)


def parse_whatsapp_export(raw_text: str) -> list[dict]:
    """Parse Android and iOS WhatsApp .txt exports into message dicts (skipping media/system lines)."""
    messages: list[dict] = []
    sender_map: dict[str, str] = {}

    def _tok(sender: str) -> str:
        s = sender.strip()
        if s not in sender_map:
            sender_map[s] = f"Member_{len(sender_map) + 1}"
        return sender_map[s]

    current: dict | None = None
    for raw_line in raw_text.splitlines():
        line = raw_line.rstrip("\r\n").lstrip("\ufeff")
        m = ANDROID_RE.match(line) or IOS_RE.match(line)
        if m:
            if current is not None:
                messages.append(current)
            date_s, time_s, sender, body = m.groups()
            current = {
                "ts": f"{date_s} {time_s}".strip(),
                "sender_token": _tok(sender),
                "text": body.strip(),
            }
        elif SYSTEM_LINE_RE.match(line):
            # System event (e.g. "Messages and calls are end-to-end encrypted")
            if current is not None:
                messages.append(current)
                current = None
        elif current is not None and line.strip():
            current["text"] = (current["text"] + " " + line.strip()).strip()

    if current is not None:
        messages.append(current)

    cleaned: list[dict] = []
    for msg in messages:
        body = msg["text"]
        if not body or body in ("<Media omitted>", "image omitted", "video omitted", "This message was deleted"):
            continue
        cleaned.append(msg)
    return cleaned


def strip_pii(text: str) -> str:
    """Redact phone numbers, emails, and leading 'Name:' prefixes before any API call."""
    out = EMAIL_RE.sub("[EMAIL]", text)
    out = PHONE_RE.sub("[PHONE]", out)
    out = re.sub(r"^\s*[^:\n]{1,40}:\s+", "", out)
    return out.strip()


def is_candidate_forward(text: str) -> bool:
    if len(text) >= 60:
        return True
    if URL_RE.search(text):
        return True
    if re.search(r"\b\d{6,}\b", text):
        return True
    if re.search(r"forward(?:ed)?(?:\s+many\s+times)?", text, re.IGNORECASE):
        return True
    return False


def scan_chat_messages(
    raw_texts: list[str] | str,
    *,
    matcher: WarningMatcher,
    scorer: ScamScorer,
    centering_stats: dict,
    alpha: float,
    tau_c: float = 0.68,
    tau_scam: float = 0.08,
    embed_fn: Callable[..., np.ndarray] = embed,
) -> dict:
    """Parse (if str) or accept pre-parsed list, strip PII, batch-embed candidates, match & group."""
    if isinstance(raw_texts, str):
        parsed = parse_whatsapp_export(raw_texts)
    else:
        parsed = [
            {"ts": f"msg_{i+1}", "sender_token": f"Member_{(i % 4) + 1}", "text": t}
            for i, t in enumerate(raw_texts)
        ]

    cand_indices: list[int] = []
    cand_clean: list[str] = []
    hash_to_unique_pos: dict[str, int] = {}
    unique_texts: list[str] = []
    cand_unique_map: list[int] = []

    for i, msg in enumerate(parsed):
        clean = strip_pii(msg["text"])
        msg["clean_text"] = clean
        msg["script"] = script_of(clean)
        if is_candidate_forward(clean):
            cand_indices.append(i)
            cand_clean.append(clean)
            h = hashlib.sha256(clean.encode("utf-8")).hexdigest()
            if h not in hash_to_unique_pos:
                hash_to_unique_pos[h] = len(unique_texts)
                unique_texts.append(clean)
            cand_unique_map.append(hash_to_unique_pos[h])

    unique_centered = (
        apply_centering(
            embed_fn(unique_texts, purpose="chat"),
            [script_of(t) for t in unique_texts],
            centering_stats,
            alpha,
        )
        if unique_texts
        else np.zeros((0, len(centering_stats["mu_global"])), dtype=np.float32)
    )

    # Group unique candidates via greedy cosine >= tau_c
    unique_groups: list[int] = [-1] * len(unique_texts)
    group_reps: list[int] = []
    for u_idx in range(len(unique_texts)):
        v = unique_centered[u_idx]
        assigned = -1
        for gid, rep_idx in enumerate(group_reps):
            if float(np.dot(v, unique_centered[rep_idx])) >= tau_c:
                assigned = gid
                break
        if assigned == -1:
            assigned = len(group_reps)
            group_reps.append(u_idx)
        unique_groups[u_idx] = assigned

    timeline: list[dict] = []
    group_buckets: dict[str, dict] = {}
    cand_lookup = {idx: pos for pos, idx in enumerate(cand_indices)}

    for idx, msg in enumerate(parsed):
        if idx not in cand_lookup:
            timeline.append({
                "ts": msg["ts"],
                "sender_token": msg["sender_token"],
                "text": msg["clean_text"],
                "script": msg["script"],
                "status": "unflagged",
                "matches": [],
                "scam_scores": {},
                "type": None,
                "group_id": None,
            })
            continue

        cpos = cand_lookup[idx]
        upos = cand_unique_map[cpos]
        vec = unique_centered[upos]
        mres = matcher.match_vector(vec, msg["script"])
        sres = scorer.score_vector(vec)
        gid = f"grp_{unique_groups[upos]:03d}"

        flagged = mres["status"] in ("match", "weak") or sres["risk"] >= tau_scam
        row = {
            "ts": msg["ts"],
            "sender_token": msg["sender_token"],
            "text": msg["clean_text"],
            "script": msg["script"],
            "status": mres["status"] if flagged else "unflagged",
            "matches": mres["matches"],
            "pair_versions": mres["pair_versions"],
            "neighbors": mres["neighbors"],
            "scam_scores": sres["scam_scores"],
            "type": sres["best_type"] if flagged else None,
            "group_id": gid if flagged else None,
        }
        timeline.append(row)

        if flagged:
            b = group_buckets.setdefault(
                gid,
                {"group_id": gid, "count": 0, "scripts": set(), "type": row["type"], "top_match": row["matches"][0] if row["matches"] else None},
            )
            b["count"] += 1
            b["scripts"].add(msg["script"])

    groups = [
        {
            "group_id": g["group_id"],
            "count": g["count"],
            "scripts": sorted(g["scripts"]),
            "n_scripts": len(g["scripts"]),
            "type": g["type"],
            "top_match": g["top_match"],
        }
        for g in sorted(group_buckets.values(), key=lambda x: -x["count"])
    ]
    return {"timeline": timeline, "groups": groups}
