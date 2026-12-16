#!/usr/bin/env python3
"""Generate contract-compliant fixtures in contracts/fixtures/ (for Lane C UI testing only)."""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX_DIR = ROOT / "contracts" / "fixtures"
STATIC_DIR = ROOT / "data" / "static"


def main() -> None:
    FIX_DIR.mkdir(parents=True, exist_ok=True)
    speakers_data = json.loads((STATIC_DIR / "speakers.json").read_text(encoding="utf-8"))["speakers"]

    # 30 realistic fixture items across 6 languages (hi, en, ta, bn, mr, or) + 3 scam clusters
    items = [
        # Cluster 1: digital_arrest (warned in hi, en, ta; gap in mr, or; nodata in bn)
        ("w_da_hi_1", "warning", "hi", "devanagari", "PIB Fact Check: सीबीआई या पुलिस कभी वीडियो कॉल पर डिजिटल अरेस्ट नहीं करती। ऐसे कॉल तुरंत 1930 पर रिपोर्ट करें।", "PIB Fact Check", "https://factcheck.pib.gov.in/", "2026-10-05", "advisory", "digital_arrest", "pair_da_1", "dev", False),
        ("w_da_en_1", "warning", "en", "latin", "I4C Advisory: No law enforcement agency conducts 'digital arrest' or demands money over Skype/WhatsApp video calls.", "I4C Cyber Dost", "https://cybercrime.gov.in/", "2026-10-05", "advisory", "digital_arrest", "pair_da_1", "dev", False),
        ("w_da_ta_1", "warning", "ta", "tamil", "சைபர் கிரைம் எச்சரிக்கை: சிபிஐ அல்லது போலீஸ் பெயரில் வீடியோ காலில் 'டிஜிட்டல் கைது' மிரட்டல் வந்தால் பணம் அனுப்பாதீர்கள்.", "TN Cyber Crime", "https://cybercrime.gov.in/", "2026-10-12", "advisory", "digital_arrest", "pair_da_1", "dev", False),
        ("s_da_hi_1", "scam_exemplar", "hi", "devanagari", "आपका पार्सल मुंबई कस्टम में ड्रग्स के साथ पकड़ा गया है। अभी स्काइप पर जुड़ें वरना डिजिटल अरेस्ट वारंट जारी होगा।", "Cyber Dost Advisory", "https://cybercrime.gov.in/", "2026-10-03", "false", "digital_arrest", "pair_da_1", "dev", True),
        ("s_da_mr_1", "scam_exemplar", "mr", "devanagari", "तुमच्या आधारवर सिमकार्ड आणि मनी लाँड्रिंग केस आहे, लगेच व्हिडिओ कॉलवर या नाहीतर डिजिटल अटक होईल.", "Constructed Fixture", "https://cybercrime.gov.in/", "2026-11-02", "false", "digital_arrest", "pair_da_1", "test", True),
        ("r_da_mr_1", "report", "mr", "devanagari", "पुण्यात डिजिटल अटक भीतीने ज्येष्ठ नागरिकाची ४५ लाखांची फसवणूक, सायबर पोलिसांत गुन्हा.", "Regional News Fixture", "https://news.example.in/mr/1", "2026-11-10", None, "digital_arrest", None, "dev", True),
        ("r_da_or_1", "report", "or", "odia", "ଭୁବନେଶ୍ୱରରେ ଡିଜିଟାଲ ଆରେଷ୍ଟ ନାଁରେ ଠକେଇ, ସାଇବର ଥାନାରେ ଅଭିଯୋଗ.", "Regional News Fixture", "https://news.example.in/or/1", "2026-11-18", None, "digital_arrest", None, "test", True),

        # Cluster 2: kyc_freeze (warned in hi, en, bn, mr; gap in ta; nodata in or)
        ("w_kyc_hi_1", "warning", "hi", "devanagari", "RBI कहता है: केवाईसी अपडेट के नाम पर अनजान लिंक पर क्लिक न करें या ओटीपी साझा न करें।", "RBI Kehta Hai", "https://rbi.org.in/", "2026-09-12", "advisory", "kyc_freeze", "pair_kyc_1", "dev", False),
        ("w_kyc_en_1", "warning", "en", "latin", "RBI Caution: Banks never ask you to update KYC via suspicious SMS links or share OTP/PIN to prevent account freeze.", "RBI Kehta Hai", "https://rbi.org.in/", "2026-09-12", "advisory", "kyc_freeze", "pair_kyc_1", "dev", False),
        ("w_kyc_bn_1", "warning", "bn", "bengali", "আরবিআই সতর্কতা: কেওয়াইসি আপডেটের নামে অজানা লিঙ্কে ক্লিক করবেন না বা ওটিপি দেবেন না।", "RBI Kehta Hai", "https://rbi.org.in/", "2026-09-15", "advisory", "kyc_freeze", "pair_kyc_1", "dev", False),
        ("w_kyc_mr_1", "warning", "mr", "devanagari", "आरबीआय सावधान: केवायसी अपडेटसाठी आलेल्या अनोळखी लिंकवर क्लिक करू नका किंवा ओटीपी देऊ नका.", "RBI Kehta Hai", "https://rbi.org.in/", "2026-09-18", "advisory", "kyc_freeze", "pair_kyc_1", "test", False),
        ("s_kyc_hi_1", "scam_exemplar", "hi", "devanagari", "प्रिय ग्राहक, आपका एसबीआई खाता केवाईसी न होने के कारण आज रात 9 बजे बंद कर दिया जाएगा। तुरंत लिंक पर अपडेट करें।", "RBI Awareness", "https://rbi.org.in/", "2026-09-10", "false", "kyc_freeze", "pair_kyc_1", "dev", True),
        ("s_kyc_ta_1", "scam_exemplar", "ta", "tamil", "உங்கள் வங்கி கணக்கு KYC முடக்கப்படும். உடனே லிங்கை கிளிக் செய்து OTP பகிரவும்.", "Constructed Fixture", "https://rbi.org.in/", "2026-10-20", "false", "kyc_freeze", "pair_kyc_1", "test", True),
        ("r_kyc_ta_1", "report", "ta", "tamil", "சென்னையில் கேஒய்சி அப்டேட் மோசடியில் 12 லட்சம் ரூபாய் இழந்த முதியவர்.", "Regional News Fixture", "https://news.example.in/ta/1", "2026-10-22", None, "kyc_freeze", None, "dev", True),

        # Cluster 3: electricity_disconnect (warned in hi, en; gap in bn, mr; nodata in ta, or)
        ("w_el_hi_1", "warning", "hi", "devanagari", "PIB Fact Check: बिजली बिल अपडेट न होने पर कनेक्शन कटने वाले एसएमएस फर्जी हैं, दिए गए नंबर पर कॉल न करें।", "PIB Fact Check", "https://factcheck.pib.gov.in/", "2026-08-20", "false", "electricity_disconnect", "pair_el_1", "dev", False),
        ("w_el_en_1", "warning", "en", "latin", "Fake SMS warning that electricity will be disconnected tonight unless you call a personal mobile number is a scam.", "PIB Fact Check", "https://factcheck.pib.gov.in/", "2026-08-20", "false", "electricity_disconnect", "pair_el_1", "dev", False),
        ("s_el_hi_1", "scam_exemplar", "hi", "devanagari", "आपका बिजली बिल अपडेट नहीं हुआ है, आज रात 9:30 बजे कनेक्शन काट दिया जाएगा। तुरंत 98XXXXXX10 पर कॉल करें।", "PIB Fact Check", "https://factcheck.pib.gov.in/", "2026-08-18", "false", "electricity_disconnect", "pair_el_1", "dev", True),
        ("r_el_bn_1", "report", "bn", "bengali", "বিদ্যুৎ বিল আপডেটের ভুয়ো মেসেজে প্রতারণা, কলকাতায় অভিযোগ দায়ের।", "Regional News Fixture", "https://news.example.in/bn/1", "2026-11-05", None, "electricity_disconnect", None, "dev", True),
        ("r_el_mr_1", "report", "mr", "devanagari", "वीज बिल थकबाकीच्या बनावट मेसेजद्वारे नाशिकमध्ये फसवणूक.", "Regional News Fixture", "https://news.example.in/mr/2", "2026-11-07", None, "electricity_disconnect", None, "test", True),

        # Legit exemplars (hard negatives)
        ("l_en_1", "legit_exemplar", "en", "latin", "RBI Reminder: Please visit your home branch or official bank portal for periodic Re-KYC. Never share OTP or PIN.", "RBI Awareness", "https://rbi.org.in/", "2026-09-01", "true", "kyc_freeze", None, "dev", False),
        ("l_hi_1", "legit_exemplar", "hi", "devanagari", "भारतीय रिज़र्व बैंक: बैंक कभी भी फोन या एसएमएस पर पिन, पासवर्ड या ओटीपी नहीं मांगता।", "RBI Kehta Hai", "https://rbi.org.in/", "2026-09-01", "true", "kyc_freeze", None, "dev", False),
        ("l_ta_1", "legit_exemplar", "ta", "tamil", "ரிசர்வ் வங்கி அறிவிப்பு: வங்கிகள் ஒருபோதும் OTP அல்லது PIN எண்ணை தொலைபேசியில் கேட்பதில்லை.", "RBI Kehta Hai", "https://rbi.org.in/", "2026-09-01", "true", "kyc_freeze", None, "test", False),
        ("l_bn_1", "legit_exemplar", "bn", "bengali", "রিজার্ভ ব্যাংক অফ ইন্ডিয়া: নিজের ব্যাংক শাখা বা অফিসিয়াল অ্যাপ থেকেই কেওয়াইসি সম্পন্ন করুন।", "RBI Kehta Hai", "https://rbi.org.in/", "2026-09-01", "true", "kyc_freeze", None, "dev", False),
        ("l_mr_1", "legit_exemplar", "mr", "devanagari", "पोलीस विभाग: कोणत्याही तपासासाठी पोलीस व्हिडिओ कॉलवर पैशांची मागणी करत नाहीत.", "MH Cyber", "https://cybercrime.gov.in/", "2026-10-01", "true", "digital_arrest", None, "test", False),

        # Extra warnings/reports for density (~30 items total)
        ("w_upi_hi_1", "warning", "hi", "devanagari", "NPCI चेतावनी: पैसे प्राप्त करने के लिए कभी भी यूपीआई पिन दर्ज न करें या क्यूआर कोड स्कैन न करें।", "NPCI UPI Chalega", "https://npci.org.in/", "2026-10-14", "advisory", "upi_refund_qr", "pair_upi_1", "dev", False),
        ("w_upi_en_1", "warning", "en", "latin", "NPCI: You never need to enter a UPI PIN or scan a QR code to receive money or a refund.", "NPCI UPI Chalega", "https://npci.org.in/", "2026-10-14", "advisory", "upi_refund_qr", "pair_upi_1", "dev", False),
        ("s_upi_or_1", "scam_exemplar", "or", "odia", "ଆପଣଙ୍କୁ ୫୦୦୦ ଟଙ୍କା କ୍ୟାଶବ୍ୟାକ ମିଳିଛି, ପାଇବା ପାଇଁ QR କୋଡ୍ ସ୍କାନ କରି UPI PIN ଦିଅନ୍ତୁ।", "Constructed Fixture", "https://npci.org.in/", "2026-11-01", "false", "upi_refund_qr", "pair_upi_1", "test", True),
        ("r_upi_hi_1", "report", "hi", "devanagari", "क्यूआर कोड स्कैन कराकर यूपीआई से दो लाख की ठगी का मामला दर्ज।", "Regional News Fixture", "https://news.example.in/hi/1", "2026-11-12", None, "upi_refund_qr", None, "dev", True),
        ("w_gov_en_1", "warning", "en", "latin", "PIB Fact Check: Viral message claiming free smartphones or laptops for students under a central scheme is fake.", "PIB Fact Check", "https://factcheck.pib.gov.in/", "2026-10-25", "false", "fake_govt_scheme", "pair_gov_1", "dev", False),
        ("w_gov_hi_1", "warning", "hi", "devanagari", "PIB Fact Check: छात्रों को मुफ्त लैपटॉप या स्मार्टफोन देने वाली वायरल सरकारी योजना का दावा फर्जी है।", "PIB Fact Check", "https://factcheck.pib.gov.in/", "2026-10-25", "false", "fake_govt_scheme", "pair_gov_1", "test", False),
    ]

    corpus = []
    for idx, row in enumerate(items):
        corpus.append({
            "id": row[0],
            "type": row[1],
            "lang": row[2],
            "script": row[3],
            "text": row[4][:300],
            "source": row[5],
            "url": row[6],
            "date": row[7],
            "verdict": row[8],
            "scam_type": row[9],
            "pair_id": row[10],
            "split": row[11],
            "constructed": row[12],
            "vec_idx": idx,
        })

    (FIX_DIR / "corpus.json").write_text(json.dumps(corpus, ensure_ascii=False, indent=2), encoding="utf-8")

    clusters = [
        {
            "cluster_id": "cluster_digital_arrest",
            "scam_type": "digital_arrest",
            "medoid_id": "w_da_en_1",
            "member_ids": ["w_da_hi_1", "w_da_en_1", "w_da_ta_1", "s_da_hi_1", "s_da_mr_1", "r_da_mr_1", "r_da_or_1"],
            "by_lang": {
                "hi": {"warnings": 1, "reports": 0, "exemplars": 1},
                "en": {"warnings": 1, "reports": 0, "exemplars": 0},
                "ta": {"warnings": 1, "reports": 0, "exemplars": 0},
                "mr": {"warnings": 0, "reports": 1, "exemplars": 1},
                "or": {"warnings": 0, "reports": 1, "exemplars": 0},
                "bn": {"warnings": 0, "reports": 0, "exemplars": 0},
            },
        },
        {
            "cluster_id": "cluster_kyc_freeze",
            "scam_type": "kyc_freeze",
            "medoid_id": "w_kyc_en_1",
            "member_ids": ["w_kyc_hi_1", "w_kyc_en_1", "w_kyc_bn_1", "w_kyc_mr_1", "s_kyc_hi_1", "s_kyc_ta_1", "r_kyc_ta_1"],
            "by_lang": {
                "hi": {"warnings": 1, "reports": 0, "exemplars": 1},
                "en": {"warnings": 1, "reports": 0, "exemplars": 0},
                "bn": {"warnings": 1, "reports": 0, "exemplars": 0},
                "mr": {"warnings": 1, "reports": 0, "exemplars": 0},
                "ta": {"warnings": 0, "reports": 1, "exemplars": 1},
                "or": {"warnings": 0, "reports": 0, "exemplars": 0},
            },
        },
        {
            "cluster_id": "cluster_electricity_disconnect",
            "scam_type": "electricity_disconnect",
            "medoid_id": "w_el_en_1",
            "member_ids": ["w_el_hi_1", "w_el_en_1", "s_el_hi_1", "r_el_bn_1", "r_el_mr_1"],
            "by_lang": {
                "hi": {"warnings": 1, "reports": 0, "exemplars": 1},
                "en": {"warnings": 1, "reports": 0, "exemplars": 0},
                "bn": {"warnings": 0, "reports": 1, "exemplars": 0},
                "mr": {"warnings": 0, "reports": 1, "exemplars": 0},
                "ta": {"warnings": 0, "reports": 0, "exemplars": 0},
                "or": {"warnings": 0, "reports": 0, "exemplars": 0},
            },
        },
    ]
    (FIX_DIR / "clusters.json").write_text(json.dumps(clusters, ensure_ascii=False, indent=2), encoding="utf-8")

    langs = ["hi", "en", "ta", "bn", "mr", "or"]
    cells = []
    for cl in clusters:
        for lang in langs:
            counts = cl["by_lang"].get(lang, {"warnings": 0, "reports": 0, "exemplars": 0})
            w = counts["warnings"]
            r = counts["reports"]
            status = "warned" if w > 0 else ("gap" if r > 0 else "nodata")
            cells.append({
                "cluster_id": cl["cluster_id"],
                "lang": lang,
                "warnings": w,
                "reports": r,
                "status": status,
            })

    gap_matrix = {
        "clusters": [c["cluster_id"] for c in clusters],
        "languages": langs,
        "cells": cells,
        "speakers": {lang: int(speakers_data[lang]) for lang in langs},
    }
    (FIX_DIR / "gap_matrix.json").write_text(json.dumps(gap_matrix, ensure_ascii=False, indent=2), encoding="utf-8")

    # Deterministic 2D layouts (raw clustered by script, centered clustered by scam_type)
    script_centers = {
        "devanagari": (-0.55, 0.45),
        "latin": (0.55, 0.45),
        "tamil": (-0.55, -0.55),
        "bengali": (0.55, -0.55),
        "odia": (0.0, -0.75),
    }
    scam_centers = {
        "digital_arrest": (-0.6, 0.5),
        "kyc_freeze": (0.6, 0.5),
        "electricity_disconnect": (0.0, -0.6),
        "upi_refund_qr": (-0.6, -0.4),
        "fake_govt_scheme": (0.6, -0.4),
    }
    ids = [item["id"] for item in corpus]
    xy_raw = []
    xy_cen = []
    for i, item in enumerate(corpus):
        ang = (i * 2.39996) % (2 * math.pi)
        r = 0.14 + (i % 5) * 0.03
        sx, sy = script_centers.get(item["script"], (0.0, 0.0))
        xy_raw.append([round(max(-1.0, min(1.0, sx + r * math.cos(ang))), 4), round(max(-1.0, min(1.0, sy + r * math.sin(ang))), 4)])
        cx, cy = scam_centers.get(item["scam_type"] or "digital_arrest", (0.0, 0.0))
        xy_cen.append([round(max(-1.0, min(1.0, cx + r * math.cos(ang))), 4), round(max(-1.0, min(1.0, cy + r * math.sin(ang))), 4)])

    (FIX_DIR / "layout_raw.json").write_text(json.dumps({"ids": ids, "xy": xy_raw}, indent=2), encoding="utf-8")
    (FIX_DIR / "layout_centered.json").write_text(json.dumps({"ids": ids, "xy": xy_cen}, indent=2), encoding="utf-8")

    lineage = [
        {
            "cluster_id": "cluster_digital_arrest",
            "nodes": [
                {"id": "s_da_hi_1", "date": "2026-10-03", "lang": "hi"},
                {"id": "w_da_hi_1", "date": "2026-10-05", "lang": "hi"},
                {"id": "w_da_en_1", "date": "2026-10-05", "lang": "en"},
                {"id": "w_da_ta_1", "date": "2026-10-12", "lang": "ta"},
                {"id": "s_da_mr_1", "date": "2026-11-02", "lang": "mr"},
                {"id": "r_da_mr_1", "date": "2026-11-10", "lang": "mr"},
                {"id": "r_da_or_1", "date": "2026-11-18", "lang": "or"},
            ],
            "edges": [
                {"from": "s_da_hi_1", "to": "w_da_en_1", "sim_delta": 0.84},
                {"from": "w_da_en_1", "to": "w_da_ta_1", "sim_delta": 0.81},
                {"from": "w_da_hi_1", "to": "s_da_mr_1", "sim_delta": 0.79},
                {"from": "s_da_mr_1", "to": "r_da_or_1", "sim_delta": 0.74},
            ],
            "emerging": ["r_da_or_1"],
        }
    ]
    (FIX_DIR / "lineage.json").write_text(json.dumps(lineage, ensure_ascii=False, indent=2), encoding="utf-8")

    samples = [
        {
            "id": "sample_da_mr",
            "label": "Marathi · Digital Arrest (constructed)",
            "text": "तुमच्या आधारवर सिमकार्ड आणि मनी लाँड्रिंग केस आहे, लगेच व्हिडिओ कॉलवर या नाहीतर डिजिटल अटक होईल.",
            "script": "devanagari",
            "result": {
                "status": "match",
                "matches": [
                    {"id": "w_da_hi_1", "sim": 0.82},
                    {"id": "w_da_en_1", "sim": 0.79},
                    {"id": "w_da_ta_1", "sim": 0.76},
                ],
                "pair_versions": ["w_da_hi_1", "w_da_en_1", "w_da_ta_1"],
                "scam_scores": {"digital_arrest": 0.24, "parcel_customs": 0.08, "kyc_freeze": -0.02},
                "sentences": [
                    {
                        "text": "तुमच्या आधारवर सिमकार्ड आणि मनी लाँड्रिंग केस आहे, लगेच व्हिडिओ कॉलवर या नाहीतर डिजिटल अटक होईल.",
                        "start": 0,
                        "end": 99,
                        "score": 0.24,
                        "type": "digital_arrest",
                        "advisory_id": "w_da_hi_1",
                    }
                ],
                "neighbors": [
                    {"id": "w_da_en_1", "sim": 0.79},
                    {"id": "w_da_ta_1", "sim": 0.76},
                    {"id": "s_da_hi_1", "sim": 0.83},
                ],
            },
        },
        {
            "id": "sample_kyc_ta",
            "label": "Tamil · KYC Freeze (constructed)",
            "text": "உங்கள் வங்கி கணக்கு KYC முடக்கப்படும். உடனே லிங்கை கிளிக் செய்து OTP பகிரவும்.",
            "script": "tamil",
            "result": {
                "status": "match",
                "matches": [
                    {"id": "w_kyc_en_1", "sim": 0.81},
                    {"id": "w_kyc_hi_1", "sim": 0.78},
                    {"id": "w_kyc_bn_1", "sim": 0.75},
                ],
                "pair_versions": ["w_kyc_hi_1", "w_kyc_en_1", "w_kyc_bn_1", "w_kyc_mr_1"],
                "scam_scores": {"kyc_freeze": 0.21, "upi_refund_qr": 0.05, "digital_arrest": -0.03},
                "sentences": [
                    {"text": "உங்கள் வங்கி கணக்கு KYC முடக்கப்படும்.", "start": 0, "end": 37, "score": 0.14, "type": "kyc_freeze", "advisory_id": "w_kyc_en_1"},
                    {"text": "உடனே லிங்கை கிளிக் செய்து OTP பகிரவும்.", "start": 38, "end": 78, "score": 0.23, "type": "kyc_freeze", "advisory_id": "w_kyc_en_1"},
                ],
                "neighbors": [
                    {"id": "w_kyc_en_1", "sim": 0.81},
                    {"id": "w_kyc_hi_1", "sim": 0.78},
                    {"id": "w_kyc_bn_1", "sim": 0.75},
                ],
            },
        },
        {
            "id": "sample_abstain_en",
            "label": "English · Benign message (abstain)",
            "text": "Meeting moved to 4 PM in conference room B. Please bring the Q3 budget sheet.",
            "script": "latin",
            "result": {
                "status": "abstain",
                "matches": [{"id": "w_kyc_en_1", "sim": 0.29}],
                "pair_versions": [],
                "scam_scores": {"kyc_freeze": -0.11, "digital_arrest": -0.14},
                "sentences": [],
                "neighbors": [{"id": "l_en_1", "sim": 0.31}],
            },
        },
    ]
    (FIX_DIR / "samples.json").write_text(json.dumps(samples, ensure_ascii=False, indent=2), encoding="utf-8")

    eval_fixture = {
        "meta": {"is_fixture": True, "note": "Contract fixture only — replaced by real eval/run_all.py output."},
        "E1": {"n": 0, "recall_at_5_raw": 0.0, "recall_at_5_centered": 0.0, "alpha_sweep": []},
        "E2": {"n": 0, "tau_hi": 0.72, "tau_lo": 0.56, "precision": 0.0, "coverage": 0.0},
        "E3": {"n": 0, "auroc_knn": 0.0, "auroc_centroid": 0.0, "fpr_at_tpr90": 0.0},
        "E4": {"n": 0, "purity_at_10_raw": 0.0, "purity_at_10_centered": 0.0, "ari": 0.0},
        "E5": {"n": 40, "status": "pending_human_audit"},
        "E6": {"n": 0, "precision": 0.0, "recall": 0.0},
        "E7": {"n": 100, "status": "pending_human_audit"},
        "E8": {"n": 0, "romanized_delta_recall5": 0.0},
    }
    (FIX_DIR / "eval.json").write_text(json.dumps(eval_fixture, indent=2), encoding="utf-8")

    ledger_fixture = {
        "total_calls": 0,
        "total_texts": 0,
        "by_purpose": [],
    }
    (FIX_DIR / "ledger.json").write_text(json.dumps(ledger_fixture, indent=2), encoding="utf-8")

    sample_chat = "\n".join([
        "[CONSTRUCTED SAMPLE CHAT — FOR DEMO/TESTING ONLY]",
        "10/11/26, 09:14 - Member A: प्रिय ग्राहक, आपका एसबीआई खाता केवाईसी न होने के कारण आज रात 9 बजे बंद कर दिया जाएगा। तुरंत लिंक पर अपडेट करें।",
        "10/11/26, 09:15 - Member B: भाई यह फेक लग रहा है, क्लिक मत करना",
        "10/11/26, 11:42 - Member C: உங்கள் வங்கி கணக்கு KYC முடக்கப்படும். உடனே லிங்கை கிளிக் செய்து OTP பகிரவும்.",
        "11/11/26, 18:05 - Member A: तुमच्या आधारवर सिमकार्ड आणि मनी लाँड्रिंग केस आहे, लगेच व्हिडिओ कॉलवर या नाहीतर डिजिटल अटक होईल.",
        "12/11/26, 08:30 - Member D: Good morning everyone, chai at 4?",
        "12/11/26, 20:10 - Member E: आपका बिजली बिल अपडेट नहीं हुआ है, आज रात 9:30 बजे कनेक्शन काट दिया जाएगा। तुरंत 98XXXXXX10 पर कॉल करें।",
    ]) + "\n"
    (FIX_DIR / "sample_chat.txt").write_text(sample_chat, encoding="utf-8")


if __name__ == "__main__":
    main()
