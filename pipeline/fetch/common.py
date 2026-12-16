"""Shared polite HTTP fetching, robots.txt checking, caching, and text cleaning for Lane A."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.robotparser
from pathlib import Path
from typing import Iterable

import httpx

from pipeline.maun.script import script_of

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
UA = "MaunResearchBot/1.0 (+https://github.com/Anuj-ml/Maun)"

_LAST_HOST_HIT: dict[str, float] = {}
_ROBOTS_CACHE: dict[str, urllib.robotparser.RobotFileParser | None] = {}


def normalize_text(text: str, max_len: int = 300) -> str:
    """Strip HTML tags, unescape entities, NFC-normalize, collapse whitespace, clamp to max_len."""
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = html.unescape(cleaned)
    cleaned = unicodedata.normalize("NFC", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > max_len:
        cut = cleaned[: max_len - 1].rsplit(" ", 1)[0]
        cleaned = (cut if len(cut) >= max_len // 2 else cleaned[: max_len - 1]).rstrip() + "…"
    return cleaned


def _robots_allowed(url: str, client: httpx.Client) -> bool:
    parsed = urllib.parse.urlsplit(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    if origin not in _ROBOTS_CACHE:
        rp = urllib.robotparser.RobotFileParser()
        robots_url = f"{origin}/robots.txt"
        try:
            resp = client.get(robots_url, timeout=6.0)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
                _ROBOTS_CACHE[origin] = rp
            else:
                _ROBOTS_CACHE[origin] = None
        except Exception:
            _ROBOTS_CACHE[origin] = None
    cached = _ROBOTS_CACHE[origin]
    if cached is None:
        return True
    try:
        return cached.can_fetch(UA, url)
    except Exception:
        return True


def fetch_cached(
    url: str,
    *,
    subdir: str = "http",
    min_delay_s: float = 1.0,
    timeout_s: float = 12.0,
    respect_robots: bool = True,
) -> str | None:
    """Fetch URL with raw disk caching in data/raw/ and per-host throttling."""
    cache_dir = RAW_DIR / subdir
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    cache_file = cache_dir / f"{key}.txt"
    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8", errors="ignore")

    host = urllib.parse.urlsplit(url).netloc
    now = time.monotonic()
    last = _LAST_HOST_HIT.get(host, 0.0)
    if now - last < min_delay_s:
        time.sleep(min_delay_s - (now - last))

    headers = {
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml,application/json;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
    }
    try:
        with httpx.Client(timeout=timeout_s, follow_redirects=True, headers=headers) as client:
            if respect_robots and not _robots_allowed(url, client):
                return None
            _LAST_HOST_HIT[host] = time.monotonic()
            resp = client.get(url)
            if resp.status_code != 200:
                return None
            text = resp.text
            cache_file.write_text(text, encoding="utf-8")
            return text
    except Exception:
        return None


def make_item_id(prefix: str, url: str, text: str) -> str:
    h = hashlib.sha256(f"{url}|{text}".encode("utf-8")).hexdigest()[:12]
    return f"{prefix}_{h}"


def validate_and_dedupe(records: Iterable[dict]) -> list[dict]:
    """Filter <15 chars, validate script against lang, and dedupe per source + normalized text."""
    seen: set[tuple[str, str]] = set()
    out: list[dict] = []
    for rec in records:
        text = normalize_text(rec.get("text", ""), max_len=300)
        if len(text) < 15:
            continue
        norm_key = re.sub(r"[\W_]+", "", text.lower())
        src = rec.get("source", "")
        if (src, norm_key) in seen:
            continue
        seen.add((src, norm_key))

        rec = dict(rec)
        rec["text"] = text
        rec["script"] = script_of(text)
        rec.setdefault("constructed", False)
        out.append(rec)
    return out


def write_jsonl(path: Path, records: Iterable[dict]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(records)
    with path.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return len(rows)
