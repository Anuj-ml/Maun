"""Fetch multilingual news headlines (reports) across Indian languages via RSS."""
from __future__ import annotations

import time
from datetime import datetime, timezone

import feedparser
import httpx

from pipeline.fetch.common import (
    PROCESSED_DIR,
    RAW_DIR,
    UA,
    make_item_id,
    normalize_text,
    validate_and_dedupe,
    write_jsonl,
)
from pipeline.fetch.factcheckers import _expected_script_ok, _fetch_text_cached
from pipeline.fetch.scam_classifier import ScamTypeClassifier
from pipeline.maun.script import script_of

GOOGLE_NEWS_LANGS = ["hi", "bn", "mr", "te", "ta", "gu", "ml", "pa", "kn", "en"]

BBC_FEEDS = [
    ("hi", "https://feeds.bbci.co.uk/hindi/rss.xml"),
    ("ta", "https://feeds.bbci.co.uk/tamil/rss.xml"),
    ("te", "https://feeds.bbci.co.uk/telugu/rss.xml"),
    ("bn", "https://feeds.bbci.co.uk/bengali/rss.xml"),
    ("mr", "https://feeds.bbci.co.uk/marathi/rss.xml"),
    ("gu", "https://feeds.bbci.co.uk/gujarati/rss.xml"),
    ("pa", "https://feeds.bbci.co.uk/punjabi/rss.xml"),
    ("ur", "https://feeds.bbci.co.uk/urdu/rss.xml"),
    ("ne", "https://feeds.bbci.co.uk/nepali/rss.xml"),
]

REGIONAL_FEEDS = [
    ("kn", "https://kannada.oneindia.com/rss/feeds/kannada-news-fb.xml", "OneIndia Kannada"),
    ("or", "https://dharitri.com/feed/", "Dharitri"),
    ("or", "https://dharitri.com/category/state/feed/", "Dharitri State"),
    ("or", "https://dharitri.com/category/crime/feed/", "Dharitri Crime"),
]


def _parse_entry_date(entry) -> str | None:
    dp = entry.get("published_parsed") or entry.get("updated_parsed")
    if not dp:
        return None
    return f"{dp.tm_year:04d}-{dp.tm_mon:02d}-{dp.tm_mday:02d}"


def fetch_reports() -> list[dict]:
    """Pull general + topic RSS headlines across Indian languages; validate script."""
    clf = ScamTypeClassifier()
    items: list[dict] = []

    with httpx.Client(follow_redirects=True, headers={"User-Agent": UA}) as client:
        # 1. Google News India editions (general + Nation + Business + 21d window)
        for lang in GOOGLE_NEWS_LANGS:
            urls = [
                f"https://news.google.com/rss?hl={lang}&gl=IN&ceid=IN:{lang}",
                f"https://news.google.com/rss/headlines/section/topic/NATION?hl={lang}&gl=IN&ceid=IN:{lang}",
                f"https://news.google.com/rss/headlines/section/topic/BUSINESS?hl={lang}&gl=IN&ceid=IN:{lang}",
                f"https://news.google.com/rss/search?q=India+when:21d&hl={lang}&gl=IN&ceid=IN:{lang}",
                f"https://news.google.com/rss/search?q=cyber+scam+OR+fraud+India+when:30d&hl={lang}&gl=IN&ceid=IN:{lang}",
            ]
            for u in urls:
                xml_txt = _fetch_text_cached(client, u, "gnews")
                if not xml_txt:
                    continue
                fp = feedparser.parse(xml_txt)
                feed_lang = (fp.feed.get("language") or "").lower()
                # Reject silent Hindi fallback for non-Hindi editions
                if lang != "hi" and feed_lang.startswith("hi"):
                    continue
                for entry in fp.entries:
                    title = normalize_text(entry.get("title", ""), 300)
                    link = entry.get("link", "")
                    if not _expected_script_ok(lang, script_of(title)):
                        continue
                    items.append({
                        "id": make_item_id(f"gn_{lang}", link, title),
                        "type": "report",
                        "lang": lang,
                        "text": title,
                        "source": f"Google News IN ({lang})",
                        "url": link,
                        "date": _parse_entry_date(entry),
                        "verdict": None,
                        "scam_type": clf.classify(title),
                        "pair_id": None,
                        "constructed": False,
                    })

        # 2. BBC Indian language RSS
        for lang, u in BBC_FEEDS:
            xml_txt = _fetch_text_cached(client, u, "bbc_rss")
            if not xml_txt:
                continue
            fp = feedparser.parse(xml_txt)
            for entry in fp.entries:
                title = normalize_text(entry.get("title", ""), 180)
                desc = normalize_text(entry.get("summary", ""), 180)
                text = normalize_text(f"{title} — {desc}" if desc and desc != title else title, 300)
                link = entry.get("link", "")
                if not _expected_script_ok(lang, script_of(text)):
                    continue
                items.append({
                    "id": make_item_id(f"bbc_{lang}", link, text),
                    "type": "report",
                    "lang": lang,
                    "text": text,
                    "source": f"BBC News ({lang})",
                    "url": link,
                    "date": _parse_entry_date(entry),
                    "verdict": None,
                    "scam_type": clf.classify(text),
                    "pair_id": None,
                    "constructed": False,
                })

        # 3. Regional RSS feeds (kn, or)
        for lang, u, src_name in REGIONAL_FEEDS:
            xml_txt = _fetch_text_cached(client, u, "regional_rss")
            if not xml_txt:
                continue
            fp = feedparser.parse(xml_txt)
            for entry in fp.entries:
                title = normalize_text(entry.get("title", ""), 260)
                link = entry.get("link", "")
                if not _expected_script_ok(lang, script_of(title)):
                    continue
                items.append({
                    "id": make_item_id(f"reg_{lang}", link, title),
                    "type": "report",
                    "lang": lang,
                    "text": title,
                    "source": src_name,
                    "url": link,
                    "date": _parse_entry_date(entry),
                    "verdict": None,
                    "scam_type": clf.classify(title),
                    "pair_id": None,
                    "constructed": False,
                })

    return validate_and_dedupe(items)


if __name__ == "__main__":
    rows = fetch_reports()
    n = write_jsonl(PROCESSED_DIR / "reports.jsonl", rows)
    by_lang: dict[str, int] = {}
    for r in rows:
        by_lang[r["lang"]] = by_lang.get(r["lang"], 0) + 1
    print(f"Reports: total={n}, by_lang={dict(sorted(by_lang.items()))}")
