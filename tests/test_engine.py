"""Unit tests for P3 engine modules (sentences, chat, center, match, scam_score, cluster, gap, lineage)."""
from __future__ import annotations

import numpy as np

from pipeline.maun.center import apply_centering, fit_centering_stats
from pipeline.maun.chat import parse_whatsapp_export, scan_chat_messages, strip_pii
from pipeline.maun.cluster import build_clusters
from pipeline.maun.embed import MockEmbedder
from pipeline.maun.gap import build_gap_matrix
from pipeline.maun.lineage import build_lineage
from pipeline.maun.match import WarningMatcher
from pipeline.maun.scam_score import ScamScorer
from pipeline.maun.sentences import split_sentences


def test_split_sentences_multilingual_and_urls() -> None:
    text = (
        "आपका बिजली बिल 450.50 रुपये बकाया है। तुरंत https://bit.ly/pay-now पर क्लिक करें! "
        "உங்கள் வங்கி கணக்கு முடக்கப்படும். "
        "آپ کا اکاؤنٹ بند ہو جائے گا۔ "
        "Short."
    )
    spans = split_sentences(text)
    assert len(spans) == 4
    assert "450.50" in spans[0]["text"]
    assert "https://bit.ly/pay-now" in spans[1]["text"]
    assert "உங்கள் வங்கி" in spans[2]["text"]
    assert "آپ کا اکاؤنٹ" in spans[3]["text"]


def test_whatsapp_parser_6_formats_and_pii_strip() -> None:
    android_24h = "10/11/26, 09:14 - Ramesh Kumar: Call 9876543210 or mail test@example.com for KYC update\n"
    android_12h = "10/11/2026, 9:14 pm - Priya: Check https://fake.link now for your parcel\n"
    ios_24h = "[11/11/26, 14:22:05] Suresh: Your electricity meter will be disconnected tonight at 9 PM\n"
    ios_12h = "[11/11/2026, 2:22:05 PM] Anita: Line one of long scam forward\nline two continuation here\n"
    media_and_sys = (
        "12/11/26, 08:00 - Messages and calls are end-to-end encrypted.\n"
        "12/11/26, 08:05 - Vikram: <Media omitted>\n"
    )
    parsed = parse_whatsapp_export(android_24h + android_12h + ios_24h + ios_12h + media_and_sys)
    assert len(parsed) == 4
    assert parsed[0]["sender_token"] == "Member_1"
    assert "line two continuation here" in parsed[3]["text"]

    stripped = strip_pii("Ramesh: Call +91 98765 43210 or email foo.bar@bank.in immediately")
    assert "98765" not in stripped
    assert "foo.bar@bank.in" not in stripped
    assert not stripped.startswith("Ramesh:")
    assert "[PHONE]" in stripped and "[EMAIL]" in stripped


def test_engine_pipeline_end_to_end_with_mock_embedder(tmp_path) -> None:
    mock = MockEmbedder(dims=32)
    def backend(texts, instruction, dims):
        return mock(texts, instruction, dims)
    backend.is_mock = True  # type: ignore[attr-defined]

    corpus = [
        {"id": "w1", "type": "warning", "lang": "hi", "script": "devanagari", "text": "केवाईसी अपडेट फर्जी लिंक से बचें", "scam_type": "kyc_freeze", "pair_id": "p1", "date": "2026-10-01", "vec_idx": 0},
        {"id": "w2", "type": "warning", "lang": "en", "script": "latin", "text": "Avoid fake KYC update SMS links", "scam_type": "kyc_freeze", "pair_id": "p1", "date": "2026-10-02", "vec_idx": 1},
        {"id": "w3", "type": "warning", "lang": "ta", "script": "tamil", "text": "போலி KYC லிங்க் கிளிக் செய்யாதீர்கள்", "scam_type": "kyc_freeze", "pair_id": "p1", "date": "2026-10-03", "vec_idx": 2},
        {"id": "s1", "type": "scam_exemplar", "lang": "hi", "script": "devanagari", "text": "तुरंत केवाईसी अपडेट करें वरना खाता बंद", "scam_type": "kyc_freeze", "pair_id": "p1", "date": "2026-10-01", "vec_idx": 3},
        {"id": "l1", "type": "legit_exemplar", "lang": "en", "script": "latin", "text": "Official RBI notice on branch KYC renewal", "scam_type": "kyc_freeze", "pair_id": None, "date": "2026-09-20", "vec_idx": 4},
        {"id": "r1", "type": "report", "lang": "mr", "script": "devanagari", "text": "पुण्यात केवायसी लिंक फसवणूक प्रकरण नोंद", "scam_type": "kyc_freeze", "pair_id": None, "date": "2026-10-05", "vec_idx": 5},
    ]
    vecs = mock([c["text"] for c in corpus])
    stats = fit_centering_stats(vecs, [c["script"] for c in corpus], shrinkage_k=2)
    centered = apply_centering(vecs, [c["script"] for c in corpus], stats, alpha=0.5)

    matcher = WarningMatcher(corpus, centered, stats, alpha=0.5, tau_hi=0.5, tau_lo=0.2)
    res = matcher.match_vector(centered[3], "devanagari")
    assert res["status"] in ("match", "weak", "abstain")
    assert len(res["neighbors"]) <= 3
    assert all(next(c for c in corpus if c["id"] == n["id"])["script"] != "devanagari" for n in res["neighbors"])

    scorer = ScamScorer.from_corpus(corpus, centered)
    sc = scorer.score_vector(centered[3])
    assert "kyc_freeze" in sc["scam_scores"]

    clusters, _ = build_clusters(corpus, centered, tau_c=-1.0, tau_r=-1.0, min_size=2)
    assert len(clusters) >= 1
    gap = build_gap_matrix(clusters)
    assert len(gap["languages"]) == 23
    lin = build_lineage(clusters, corpus, centered, tau_lo=0.99)
    assert len(lin) == len(clusters)

    chat_res = scan_chat_messages(
        "10/11/26, 09:14 - User: तुरंत केवाईसी अपडेट करें वरना खाता बंद हो जाएगा अभी लिंक खोलें\n",
        matcher=matcher,
        scorer=scorer,
        centering_stats=stats,
        alpha=0.5,
        embed_fn=lambda texts, purpose: mock(texts),
    )
    assert len(chat_res["timeline"]) == 1
