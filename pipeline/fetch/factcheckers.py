"""Fetch multilingual warnings and claims from Indian fact-checkers (WP REST API & RSS)."""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.parse
from pathlib import Path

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
from pipeline.fetch.scam_classifier import ScamTypeClassifier
from pipeline.maun.script import script_of

FACT_CRESCENDO_EDITIONS = [
    ("hi", "https://factcrescendo.com"),
    ("en", "https://english.factcrescendo.com"),
    ("mr", "https://marathi.factcrescendo.com"),
    ("ta", "https://tamil.factcrescendo.com"),
    ("ml", "https://www.malayalam.factcrescendo.com"),
    ("gu", "https://gujarati.factcrescendo.com"),
    ("or", "https://odia.factcrescendo.com"),
    ("as", "https://assamese.factcrescendo.com"),
    ("bn", "https://bangla.factcrescendo.com"),
    ("mni", "https://manipuri.factcrescendo.com"),
]

NEWSCHECKER_EDITIONS = [
    ("en", "https://newschecker.in"),
    ("hi", "https://newschecker.in/hi"),
    ("mr", "https://newschecker.in/mr"),
    ("ta", "https://newschecker.in/ta"),
    ("gu", "https://newschecker.in/gu"),
    ("pa", "https://newschecker.in/pa"),
    ("bn", "https://newschecker.in/bn"),
    ("ur", "https://newschecker.in/ur"),
]

VISHVAS_EDITIONS = [
    ("hi", "https://www.vishvasnews.com"),
    ("en", "https://www.vishvasnews.com/english"),
    ("bn", "https://www.vishvasnews.com/bangla"),
    ("mr", "https://www.vishvasnews.com/marathi"),
    ("ta", "https://www.vishvasnews.com/tamil"),
    ("te", "https://www.vishvasnews.com/telugu"),
    ("gu", "https://www.vishvasnews.com/gujarati"),
    ("pa", "https://www.vishvasnews.com/punjabi"),
    ("ur", "https://www.vishvasnews.com/urdu"),
    ("or", "https://www.vishvasnews.com/odia"),
    ("as", "https://www.vishvasnews.com/assamese"),
    ("ml", "https://www.vishvasnews.com/malayalam"),
]

EXTERNAL_REF_RE = re.compile(
    r"https?://(?:(?:www|mobile)\.)?(?:twitter\.com|x\.com|facebook\.com|fb\.watch|youtube\.com|youtu\.be|instagram\.com|archive\.(?:is|ph|today)|pib\.gov\.in)/[^\s\"'<>\\]+",
    re.IGNORECASE,
)


def _canonical_ref(url: str) -> str | None:
    u = url.strip().rstrip(".,;)")
    if not u:
        return None
    p = urllib.parse.urlsplit(u)
    host = p.netloc.lower().replace("www.", "").replace("mobile.", "")
    if host == "twitter.com":
        host = "x.com"
    path = p.path.rstrip("/")
    if not path or path in ("/", "/watch"):
        if "v=" in p.query:
            qs = urllib.parse.parse_qs(p.query)
            vid = qs.get("v", [""])[0]
            if vid:
                return f"youtube:{vid}"
        return None
    if host == "youtu.be":
        return f"youtube:{path.lstrip('/')}"
    if host == "x.com" and "/status/" in path:
        m = re.search(r"/status/(\d+)", path)
        if m:
            return f"xstatus:{m.group(1)}"
    if "pib.gov.in" in host and "PRID=" in p.query.upper():
        qs = urllib.parse.parse_qs(p.query)
        prid = qs.get("PRID", qs.get("prid", [""]))[0]
        if prid:
            return f"pib:{prid}"
    return f"{host}{path}"


def _extract_refs(html_blob: str, extra_urls: list[str] | None = None) -> list[str]:
    refs: list[str] = []
    for raw in EXTERNAL_REF_RE.findall(html_blob or ""):
        c = _canonical_ref(raw)
        if c and c not in refs:
            refs.append(c)
    for raw in extra_urls or []:
        if isinstance(raw, str) and raw.startswith("http"):
            c = _canonical_ref(raw)
            if c and c not in refs:
                refs.append(c)
    return refs


def _fetch_json_cached(client: httpx.Client, url: str, cache_subdir: str) -> list | dict | None:
    cdir = RAW_DIR / cache_subdir
    cdir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    cfile = cdir / f"{key}.json"
    if cfile.exists():
        return json.loads(cfile.read_text(encoding="utf-8"))
    time.sleep(0.6)
    try:
        resp = client.get(url, timeout=15.0)
        if resp.status_code != 200:
            return None
        data = resp.json()
        cfile.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data
    except Exception:
        return None


def _fetch_text_cached(client: httpx.Client, url: str, cache_subdir: str) -> str | None:
    cdir = RAW_DIR / cache_subdir
    cdir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    cfile = cdir / f"{key}.txt"
    if cfile.exists():
        return cfile.read_text(encoding="utf-8", errors="ignore")
    time.sleep(0.6)
    try:
        resp = client.get(url, timeout=15.0)
        if resp.status_code != 200:
            return None
        cfile.write_text(resp.text, encoding="utf-8")
        return resp.text
    except Exception:
        return None


def _expected_script_ok(lang: str, script: str) -> bool:
    expected = {
        "hi": {"devanagari"},
        "mr": {"devanagari"},
        "ne": {"devanagari"},
        "bn": {"bengali"},
        "as": {"bengali"},
        "ta": {"tamil"},
        "te": {"telugu"},
        "kn": {"kannada"},
        "ml": {"malayalam"},
        "gu": {"gujarati"},
        "or": {"odia"},
        "pa": {"gurmukhi"},
        "ur": {"arabic"},
        "en": {"latin"},
        "mni": {"latin", "meeteimayek", "bengali"},
    }
    allowed = expected.get(lang)
    if not allowed:
        return True
    return script in allowed or script == "mixed"


def _verdict_from_text(text: str, assessment: str = "") -> str:
    s = f"{assessment} {text}".lower()
    if "mislead" in s or "half" in s or "भ्रामक" in s or "दिशाभूल" in s:
        return "misleading"
    if "true" in s and "false" not in s and "not true" not in s:
        return "true"
    return "false"


def fetch_factcheckers(
    fc_pages: int = 3,
    nc_pages: int = 3,
    vn_pages: int = 6,
    factly_pages: int = 2,
) -> tuple[list[dict], list[dict]]:
    """Fetch warnings and scam_exemplars from Fact Crescendo, Newschecker, Vishvas News, Factly."""
    clf = ScamTypeClassifier()
    warnings: list[dict] = []
    exemplars: list[dict] = []

    with httpx.Client(follow_redirects=True, headers={"User-Agent": UA}) as client:
        # 1. Fact Crescendo
        for lang, base in FACT_CRESCENDO_EDITIONS:
            for page in range(1, fc_pages + 1):
                url = f"{base}/wp-json/wp/v2/posts?per_page=100&page={page}"
                posts = _fetch_json_cached(client, url, "factcrescendo")
                if not isinstance(posts, list) or not posts:
                    break
                for p in posts:
                    title = normalize_text(p.get("title", {}).get("rendered", ""), 200)
                    excerpt = normalize_text(p.get("excerpt", {}).get("rendered", ""), 240)
                    link = p.get("link", "")
                    date = (p.get("date") or "")[:10] or None
                    content_html = p.get("content", {}).get("rendered", "")
                    text = normalize_text(f"{title} — {excerpt}" if excerpt and excerpt != title else title, 300)
                    if not _expected_script_ok(lang, script_of(text)):
                        continue
                    refs = _extract_refs(content_html)
                    scam_type = clf.classify(f"{text} {p.get('slug', '')}")
                    warnings.append({
                        "id": make_item_id(f"fc_{lang}", link, text),
                        "type": "warning",
                        "lang": lang,
                        "text": text,
                        "source": "Fact Crescendo",
                        "url": link,
                        "date": date,
                        "verdict": _verdict_from_text(text),
                        "scam_type": scam_type,
                        "pair_id": None,
                        "refs": refs,
                        "slug": p.get("slug", ""),
                        "constructed": False,
                    })

        # 2. Newschecker (includes fact_claim & acf claim/fact fields!)
        for lang, base in NEWSCHECKER_EDITIONS:
            for page in range(1, nc_pages + 1):
                url = f"{base}/wp-json/wp/v2/posts?per_page=100&page={page}"
                posts = _fetch_json_cached(client, url, "newschecker")
                if not isinstance(posts, list) or not posts:
                    break
                for p in posts:
                    title = normalize_text(p.get("title", {}).get("rendered", ""), 200)
                    link = p.get("link", "")
                    date = (p.get("date") or "")[:10] or None
                    acf = p.get("acf") if isinstance(p.get("acf"), dict) else {}
                    overall_fact = normalize_text(str(acf.get("overall_fact") or ""), 280)
                    overall_claim = normalize_text(str(acf.get("overall_claim") or ""), 300)

                    fact_claims = p.get("fact_claim") if isinstance(p.get("fact_claim"), list) else []
                    extra_urls: list[str] = []
                    assessment = ""
                    for fc in fact_claims:
                        if not isinstance(fc, dict):
                            continue
                        if not overall_claim and fc.get("claimreviewed"):
                            overall_claim = normalize_text(str(fc["claimreviewed"]), 300)
                        if not assessment and fc.get("assessment"):
                            assessment = str(fc["assessment"])
                        app = fc.get("appearance")
                        if isinstance(app, dict) and isinstance(app.get("url"), list):
                            extra_urls.extend([u for u in app["url"] if isinstance(u, str)])

                    w_text = normalize_text(overall_fact or title, 300)
                    if not _expected_script_ok(lang, script_of(w_text)):
                        continue
                    refs = _extract_refs(p.get("content", {}).get("rendered", ""), extra_urls)
                    scam_type = clf.classify(f"{w_text} {overall_claim} {p.get('slug', '')}")
                    item_pair = f"nc_{hashlib.sha1(refs[0].encode()).hexdigest()[:10]}" if refs else None

                    warnings.append({
                        "id": make_item_id(f"nc_{lang}", link, w_text),
                        "type": "warning",
                        "lang": lang,
                        "text": w_text,
                        "source": "Newschecker",
                        "url": link,
                        "date": date,
                        "verdict": _verdict_from_text(w_text, assessment),
                        "scam_type": scam_type,
                        "pair_id": item_pair,
                        "refs": refs,
                        "slug": p.get("slug", ""),
                        "constructed": False,
                    })

                    if overall_claim and len(overall_claim) >= 20 and _expected_script_ok(lang, script_of(overall_claim)):
                        exemplars.append({
                            "id": make_item_id(f"nc_clm_{lang}", link, overall_claim),
                            "type": "scam_exemplar",
                            "lang": lang,
                            "text": overall_claim,
                            "source": "Newschecker (quoted claim)",
                            "url": link,
                            "date": date,
                            "verdict": _verdict_from_text(overall_claim, assessment),
                            "scam_type": scam_type,
                            "pair_id": item_pair,
                            "refs": refs,
                            "constructed": False,
                        })

        # 3. Factly (English + Telugu)
        for page in range(1, factly_pages + 1):
            url = f"https://factly.in/wp-json/wp/v2/posts?per_page=100&page={page}"
            posts = _fetch_json_cached(client, url, "factly")
            if not isinstance(posts, list) or not posts:
                break
            for p in posts:
                title = normalize_text(p.get("title", {}).get("rendered", ""), 200)
                excerpt = normalize_text(p.get("excerpt", {}).get("rendered", ""), 240)
                link = p.get("link", "")
                date = (p.get("date") or "")[:10] or None
                text = normalize_text(f"{title} — {excerpt}" if excerpt else title, 300)
                scr = script_of(text)
                lang = "te" if scr == "telugu" else "en"
                refs = _extract_refs(p.get("content", {}).get("rendered", ""))
                scam_type = clf.classify(f"{text} {p.get('slug', '')}")
                warnings.append({
                    "id": make_item_id(f"factly_{lang}", link, text),
                    "type": "warning",
                    "lang": lang,
                    "text": text,
                    "source": "Factly",
                    "url": link,
                    "date": date,
                    "verdict": _verdict_from_text(text),
                    "scam_type": scam_type,
                    "pair_id": None,
                    "refs": refs,
                    "slug": p.get("slug", ""),
                    "constructed": False,
                })

        # 4. Vishvas News RSS across 12 languages
        for lang, base in VISHVAS_EDITIONS:
            for page in range(1, vn_pages + 1):
                url = f"{base}/feed/" if page == 1 else f"{base}/feed/?paged={page}"
                xml_txt = _fetch_text_cached(client, url, "vishvas")
                if not xml_txt:
                    break
                fp = feedparser.parse(xml_txt)
                if not fp.entries:
                    break
                for entry in fp.entries:
                    title = normalize_text(entry.get("title", ""), 200)
                    summary = normalize_text(entry.get("summary", ""), 240)
                    link = entry.get("link", "")
                    date_parsed = entry.get("published_parsed")
                    date = (
                        f"{date_parsed.tm_year:04d}-{date_parsed.tm_mon:02d}-{date_parsed.tm_mday:02d}"
                        if date_parsed
                        else None
                    )
                    text = normalize_text(f"{title} — {summary}" if summary and summary != title else title, 300)
                    if not _expected_script_ok(lang, script_of(text)):
                        continue
                    content_val = ""
                    if entry.get("content"):
                        content_val = entry["content"][0].get("value", "")
                    refs = _extract_refs(f"{entry.get('summary', '')} {content_val}")
                    scam_type = clf.classify(f"{text} {link}")
                    warnings.append({
                        "id": make_item_id(f"vn_{lang}", link, text),
                        "type": "warning",
                        "lang": lang,
                        "text": text,
                        "source": "Vishvas News",
                        "url": link,
                        "date": date,
                        "verdict": _verdict_from_text(text),
                        "scam_type": scam_type,
                        "pair_id": None,
                        "refs": refs,
                        "slug": link.rstrip("/").rsplit("/", 1)[-1],
                        "constructed": False,
                    })

    # Cross-lingual pair linking via shared canonical external ref URLs
    ref_to_langs: dict[str, set[str]] = {}
    for item in warnings + exemplars:
        for ref in item.get("refs", []):
            ref_to_langs.setdefault(ref, set()).add(item["lang"])

    cross_refs = {ref for ref, lgs in ref_to_langs.items() if len(lgs) >= 2}
    for item in warnings + exemplars:
        for ref in item.get("refs", []):
            if ref in cross_refs:
                item["pair_id"] = f"ref_{hashlib.sha1(ref.encode()).hexdigest()[:10]}"
                break
        item.pop("refs", None)
        item.pop("slug", None)

    return validate_and_dedupe(warnings), validate_and_dedupe(exemplars)


if __name__ == "__main__":
    w, ex = fetch_factcheckers()
    n_w = write_jsonl(PROCESSED_DIR / "factcheck_warnings.jsonl", w)
    n_e = write_jsonl(PROCESSED_DIR / "factcheck_exemplars.jsonl", ex)
    pair_langs: dict[str, set[str]] = {}
    for item in w:
        if item.get("pair_id"):
            pair_langs.setdefault(item["pair_id"], set()).add(item["lang"])
    x_pairs = sum(1 for lgs in pair_langs.values() if len(lgs) >= 2)
    print(f"Fact-checkers: warnings={n_w}, exemplars={n_e}, cross_lingual_pairs={x_pairs}")
