"""Fetch official government/regulator advisories (warnings) and genuine notices (legit_exemplars)."""
from __future__ import annotations

import re

import feedparser
import httpx
from bs4 import BeautifulSoup

from pipeline.fetch.common import (
    PROCESSED_DIR,
    UA,
    make_item_id,
    normalize_text,
    validate_and_dedupe,
    write_jsonl,
)
from pipeline.fetch.factcheckers import _fetch_text_cached
from pipeline.fetch.scam_classifier import ScamTypeClassifier

RBI_FAQ_IDS = [92, 99, 112, 121, 130, 136, 138, 142, 145, 148, 151, 158]


def _extract_rbi_faq_items(html_text: str, url: str, clf: ScamTypeClassifier) -> list[dict]:
    soup = BeautifulSoup(html_text, "lxml")
    main = soup.find(id="doublescroll") or soup.find("div", class_="tablecontent2") or soup
    out: list[dict] = []
    # Extract genuine paragraph / Q&A blocks from official RBI FAQ content
    blocks = []
    for tag in main.find_all(["p", "li", "tr"]):
        t = normalize_text(tag.get_text(" ", strip=True), 300)
        if len(t) < 45:
            continue
        if any(skip in t for skip in ("About Us", "Organisation & Functions", "Half-yearly Publications", "Top © Reserve Bank")):
            continue
        blocks.append(t)

    # Deduplicate substrings and keep up to 25 clean official statements per FAQ page
    seen_prefix: set[str] = set()
    for t in blocks:
        pref = t[:40].lower()
        if pref in seen_prefix:
            continue
        seen_prefix.add(pref)
        # Skip boilerplate nav
        if t.startswith(("Home ", "Sitemap", "Contact Us")):
            continue
        out.append({
            "id": make_item_id("rbi_faq", url, t),
            "type": "legit_exemplar",
            "lang": "en",
            "text": t,
            "source": "Reserve Bank of India (RBI FAQ)",
            "url": url,
            "date": None,
            "verdict": "true",
            "scam_type": clf.classify(t),
            "pair_id": None,
            "constructed": False,
        })
        if len(out) >= 25:
            break
    return out


def fetch_gov_advisories() -> tuple[list[dict], list[dict]]:
    """Fetch official warnings and genuine notice/FAQ legit_exemplars."""
    clf = ScamTypeClassifier()
    warnings: list[dict] = []
    legits: list[dict] = []

    with httpx.Client(follow_redirects=True, headers={"User-Agent": UA}) as client:
        # 1. RBI Press Releases & Notifications RSS -> legit_exemplars (or warnings if fraud alert)
        for rss_url, src_label in [
            ("https://www.rbi.org.in/pressreleases_rss.xml", "RBI Press Release"),
            ("https://www.rbi.org.in/notifications_rss.xml", "RBI Notification"),
        ]:
            xml_txt = _fetch_text_cached(client, rss_url, "rbi")
            if not xml_txt:
                continue
            fp = feedparser.parse(xml_txt)
            for entry in fp.entries:
                title = normalize_text(entry.get("title", ""), 180)
                desc = normalize_text(entry.get("summary", ""), 180)
                text = normalize_text(f"{title} — {desc}" if desc and desc != title else title, 300)
                link = entry.get("link", rss_url)
                dp = entry.get("published_parsed")
                date = f"{dp.tm_year:04d}-{dp.tm_mon:02d}-{dp.tm_mday:02d}" if dp else None
                is_caution = any(k in text.lower() for k in ("caution", "fraud", "unauthoris", "fake", "scam", "alert"))
                item_type = "warning" if is_caution else "legit_exemplar"
                target_list = warnings if is_caution else legits
                target_list.append({
                    "id": make_item_id("rbi_rss", link, text),
                    "type": item_type,
                    "lang": "en",
                    "text": text,
                    "source": src_label,
                    "url": link,
                    "date": date,
                    "verdict": "advisory" if is_caution else "true",
                    "scam_type": clf.classify(text),
                    "pair_id": None,
                    "constructed": False,
                })

        # 2. RBI official FAQ pages -> legit_exemplars (genuine official regulatory notices/rules)
        for fid in RBI_FAQ_IDS:
            url = f"https://www.rbi.org.in/Scripts/FAQView.aspx?Id={fid}"
            html_txt = _fetch_text_cached(client, url, "rbi")
            if html_txt:
                legits.extend(_extract_rbi_faq_items(html_txt, url, clf))

        # 3. CERT-In official advisories & vulnerability notes
        for pageid in ["PUBADVLIST", "PUBVLNOTES01", "PUBVLNOTES02"]:
            url = f"https://www.cert-in.org.in/s2cMainServlet?pageid={pageid}"
            html_txt = _fetch_text_cached(client, url, "certin")
            if not html_txt:
                continue
            soup = BeautifulSoup(html_txt, "lxml")
            for a in soup.find_all("a", href=True):
                txt = normalize_text(a.get_text(" ", strip=True), 300)
                if len(txt) < 30:
                    continue
                if any(k in txt.lower() for k in ("accessibility", "skip to", "copyright", "privacy", "sitemap", "terms")):
                    continue
                href = a["href"]
                full_url = href if href.startswith("http") else f"https://www.cert-in.org.in/{href.lstrip('/')}"
                is_warn = any(k in txt.lower() for k in ("vulnerability", "multiple vulnerabilities", "phishing", "malware", "scam", "fraud", "advisory", "ciad", "civn"))
                target_list = warnings if is_warn else legits
                target_list.append({
                    "id": make_item_id("certin", full_url, txt),
                    "type": "warning" if is_warn else "legit_exemplar",
                    "lang": "en",
                    "text": txt,
                    "source": "CERT-In",
                    "url": full_url,
                    "date": None,
                    "verdict": "advisory" if is_warn else "true",
                    "scam_type": clf.classify(txt),
                    "pair_id": None,
                    "constructed": False,
                })

        # 4. Sanchar Saathi (DoT) official notices & Chakshu guidance
        ss_url = "https://sancharsaathi.gov.in/"
        ss_html = _fetch_text_cached(client, ss_url, "sancharsaathi")
        if ss_html:
            soup = BeautifulSoup(ss_html, "lxml")
            for el in soup.find_all(["p", "li"]):
                txt = normalize_text(el.get_text(" ", strip=True), 300)
                if len(txt) < 40:
                    continue
                if any(k in txt.lower() for k in ("cookie", "browser", "javascript", "copyright", "hon'ble", "twitter of")):
                    continue
                is_warn = any(k in txt.lower() for k in ("fraud", "suspected", "scam", "kyc", "impersonat", "chakshu", "disconnect"))
                target_list = warnings if is_warn else legits
                target_list.append({
                    "id": make_item_id("dot_ss", ss_url, txt),
                    "type": "warning" if is_warn else "legit_exemplar",
                    "lang": "en",
                    "text": txt,
                    "source": "DoT Sanchar Saathi",
                    "url": ss_url,
                    "date": None,
                    "verdict": "advisory" if is_warn else "true",
                    "scam_type": clf.classify(txt),
                    "pair_id": None,
                    "constructed": False,
                })

    return validate_and_dedupe(warnings), validate_and_dedupe(legits)


if __name__ == "__main__":
    w, lg = fetch_gov_advisories()
    nw = write_jsonl(PROCESSED_DIR / "gov_warnings.jsonl", w)
    nl = write_jsonl(PROCESSED_DIR / "legit_exemplars.jsonl", lg)
    print(f"Gov advisories: warnings={nw}, legit_exemplars={nl}")
