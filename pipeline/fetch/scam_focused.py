"""Fetch scam-targeted fact-checks and claims across Fact Crescendo, Newschecker, and Factly WP APIs."""
from __future__ import annotations

import hashlib

import httpx

from pipeline.fetch.common import (
    PROCESSED_DIR,
    UA,
    make_item_id,
    normalize_text,
    validate_and_dedupe,
    write_jsonl,
)
from pipeline.fetch.factcheckers import (
    FACT_CRESCENDO_EDITIONS,
    NEWSCHECKER_EDITIONS,
    _expected_script_ok,
    _extract_refs,
    _fetch_json_cached,
    _verdict_from_text,
)
from pipeline.fetch.scam_classifier import ScamTypeClassifier
from pipeline.maun.script import script_of

SCAM_QUERIES = [
    "scam",
    "fraud",
    "kyc",
    "upi",
    "digital arrest",
    "loan",
    "aadhaar",
    "electricity",
    "lottery",
    "challan",
    "parcel",
    "yojana",
    "cure",
    "sextortion",
    "customer care",
    "work from home",
]


def fetch_scam_focused() -> tuple[list[dict], list[dict]]:
    clf = ScamTypeClassifier()
    warnings: list[dict] = []
    exemplars: list[dict] = []

    with httpx.Client(follow_redirects=True, headers={"User-Agent": UA}) as client:
        for lang, base in FACT_CRESCENDO_EDITIONS:
            for q in SCAM_QUERIES:
                url = f"{base}/wp-json/wp/v2/posts?search={q.replace(' ', '+')}&per_page=25"
                posts = _fetch_json_cached(client, url, "fc_scam")
                if not isinstance(posts, list):
                    continue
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
                        "id": make_item_id(f"fc_sc_{lang}", link, text),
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
                        "constructed": False,
                    })

        for lang, base in NEWSCHECKER_EDITIONS:
            for q in SCAM_QUERIES[:10]:
                url = f"{base}/wp-json/wp/v2/posts?search={q.replace(' ', '+')}&per_page=25"
                posts = _fetch_json_cached(client, url, "nc_scam")
                if not isinstance(posts, list):
                    continue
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
                    warnings.append({
                        "id": make_item_id(f"nc_sc_{lang}", link, w_text),
                        "type": "warning",
                        "lang": lang,
                        "text": w_text,
                        "source": "Newschecker",
                        "url": link,
                        "date": date,
                        "verdict": _verdict_from_text(w_text, assessment),
                        "scam_type": scam_type,
                        "pair_id": None,
                        "refs": refs,
                        "constructed": False,
                    })
                    if overall_claim and len(overall_claim) >= 20 and _expected_script_ok(lang, script_of(overall_claim)):
                        exemplars.append({
                            "id": make_item_id(f"nc_sc_clm_{lang}", link, overall_claim),
                            "type": "scam_exemplar",
                            "lang": lang,
                            "text": overall_claim,
                            "source": "Newschecker (quoted claim)",
                            "url": link,
                            "date": date,
                            "verdict": _verdict_from_text(overall_claim, assessment),
                            "scam_type": scam_type,
                            "pair_id": None,
                            "refs": refs,
                            "constructed": False,
                        })

    # Link cross-lingual pairs across combined refs
    ref_to_langs: dict[str, set[str]] = {}
    for item in warnings + exemplars:
        for ref in item.get("refs", []):
            ref_to_langs.setdefault(ref, set()).add(item["lang"])
    cross_refs = {ref for ref, lgs in ref_to_langs.items() if len(lgs) >= 2}
    for item in warnings + exemplars:
        for ref in item.get("refs", []):
            if ref in cross_refs:
                item["pair_id"] = f"scref_{hashlib.sha1(ref.encode()).hexdigest()[:10]}"
                break
        item.pop("refs", None)

    return validate_and_dedupe(warnings), validate_and_dedupe(exemplars)


if __name__ == "__main__":
    w, ex = fetch_scam_focused()
    # Merge cleanly into existing factcheck JSONLs
    def _load(p):
        import json
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []

    w_all = validate_and_dedupe(_load(PROCESSED_DIR / "factcheck_warnings.jsonl") + w)
    ex_all = validate_and_dedupe(_load(PROCESSED_DIR / "factcheck_exemplars.jsonl") + ex)
    nw = write_jsonl(PROCESSED_DIR / "factcheck_warnings.jsonl", w_all)
    ne = write_jsonl(PROCESSED_DIR / "factcheck_exemplars.jsonl", ex_all)
    print(f"After scam-focused merge: warnings={nw}, exemplars={ne}")
