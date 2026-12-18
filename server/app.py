"""Maun FastAPI server: live Param 2 mode with automatic snapshot fallback.

Never logs user text or exposes PARAM2_API_KEY to clients.
"""
from __future__ import annotations

import json
import os
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from pipeline.maun.center import center_query, load_centering_stats
from pipeline.maun.chat import scan_chat_messages, strip_pii
from pipeline.maun.embed import embed, load_features
from pipeline.maun.match import WarningMatcher
from pipeline.maun.scam_score import ScamScorer
from pipeline.maun.script import script_of
from pipeline.maun.sentences import score_sentences

ROOT = Path(__file__).resolve().parents[1]
WEB_DATA_DIR = ROOT / "web" / "public" / "data"
WEB_DIST_DIR = ROOT / "web" / "dist"
VECTORS_DIR = ROOT / "data" / "vectors"

load_dotenv(ROOT / ".env")

app = FastAPI(title="Maun API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Simple in-memory per-IP token bucket (30 req/min)
_IP_HITS: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT_PER_MIN = 30
MAX_TEXT_CHARS = 4000
MAX_CHAT_MSGS = 200


class CheckRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TEXT_CHARS)


class ChatRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=MAX_CHAT_MSGS)


def _rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    hits = [t for t in _IP_HITS[ip] if now - t < 60.0]
    if len(hits) >= RATE_LIMIT_PER_MIN:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again in a minute.")
    hits.append(now)
    _IP_HITS[ip] = hits


class _EngineState:
    def __init__(self) -> None:
        self.loaded = False
        self.live_ready = False
        self.corpus: list[dict] = []
        self.matcher: WarningMatcher | None = None
        self.scorer: ScamScorer | None = None
        self.stats: dict = {}
        self.alpha: float = 0.75
        self.tau_s: float = 0.08
        self.tau_c: float = 0.68
        self.tau_scam: float = 0.08
        self.warning_corpus: list[dict] = []
        self.warning_vecs: np.ndarray = np.zeros((0, 1), dtype=np.float32)
        self.samples: list[dict] = []

    def ensure_loaded(self) -> None:
        if self.loaded:
            return
        samples_path = WEB_DATA_DIR / "samples.json"
        if samples_path.exists():
            self.samples = json.loads(samples_path.read_text(encoding="utf-8"))

        corpus_path = WEB_DATA_DIR / "corpus.json"
        cen_vecs_path = VECTORS_DIR / "centered_default.npy"
        stats_path = VECTORS_DIR / "centering.json"
        tuned_path = ROOT / "configs" / "tuned.yaml"

        if corpus_path.exists() and cen_vecs_path.exists() and stats_path.exists() and tuned_path.exists():
            self.corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
            cen_vecs = np.load(cen_vecs_path).astype(np.float32)
            self.stats = load_centering_stats(stats_path)
            tuned = yaml.safe_load(tuned_path.read_text(encoding="utf-8")) or {}
            self.alpha = float(tuned.get("alpha", 0.75))
            self.tau_s = float(tuned.get("tau_s", 0.08))
            self.tau_c = float(tuned.get("tau_c", 0.68))
            self.tau_scam = float(tuned.get("tau_scam", 0.08))
            self.matcher = WarningMatcher(
                self.corpus,
                cen_vecs,
                self.stats,
                alpha=self.alpha,
                tau_hi=float(tuned.get("tau_hi", 0.72)),
                tau_lo=float(tuned.get("tau_lo", 0.56)),
            )
            self.scorer = ScamScorer.from_corpus(self.corpus, cen_vecs)
            self.warning_corpus = [it for it in self.corpus if it["type"] == "warning"]
            self.warning_vecs = (
                cen_vecs[[it["vec_idx"] for it in self.warning_corpus]]
                if self.warning_corpus
                else np.zeros((0, cen_vecs.shape[1]), dtype=np.float32)
            )
            self.live_ready = True
        self.loaded = True

    def is_live_enabled(self) -> bool:
        self.ensure_loaded()
        if os.environ.get("SNAPSHOT_MODE", "").strip() == "1":
            return False
        features = load_features()
        api_key = os.environ.get("PARAM2_API_KEY", "").strip()
        base_url = os.environ.get("PARAM2_API_BASE_URL", "").strip() or str(features.get("api_base_url", "")).strip()
        return self.live_ready and bool(api_key) and bool(base_url)


STATE = _EngineState()


@app.get("/api/health")
def health() -> dict:
    live = STATE.is_live_enabled()
    features = load_features()
    base_url = os.environ.get("PARAM2_API_BASE_URL", "").strip() or str(features.get("api_base_url", "")).strip()
    return {
        "status": "ok",
        "mode": "live" if live else "snapshot",
        "snapshot_mode": not live,
        "engine_loaded": STATE.loaded,
        "engine_ready": STATE.live_ready,
        "has_api_key": bool(os.environ.get("PARAM2_API_KEY", "").strip()),
        "has_base_url": bool(base_url),
        "files": {
            "corpus": (WEB_DATA_DIR / "corpus.json").exists(),
            "centered_vectors": (VECTORS_DIR / "centered_default.npy").exists(),
            "centering_stats": (VECTORS_DIR / "centering.json").exists(),
            "tuned": (ROOT / "configs" / "tuned.yaml").exists(),
            "samples": (WEB_DATA_DIR / "samples.json").exists(),
        },
    }


@app.post("/api/check")
def check_forward(req: CheckRequest, request: Request) -> dict:
    _rate_limit(request)
    STATE.ensure_loaded()
    clean = strip_pii(req.text)
    if not clean:
        raise HTTPException(status_code=400, detail="Text is empty after PII redaction.")

    if not STATE.is_live_enabled():
        # Clean snapshot fallback: return sample match if text matches a sample, else snapshot indicator
        for smp in STATE.samples:
            if smp["text"].strip() == req.text.strip():
                return {"snapshot_mode": True, **smp["result"]}
        return {
            "snapshot_mode": True,
            "status": "abstain",
            "matches": [],
            "pair_versions": [],
            "scam_scores": {},
            "sentences": [],
            "neighbors": [],
            "message": "Demo snapshot mode: live embedding API is offline. Select a sample forward to inspect full results.",
        }

    try:
        raw_v = embed([clean], purpose="query")[0]
        q_cen = center_query(raw_v, clean, STATE.stats, STATE.alpha)
        q_scr = script_of(clean)
        assert STATE.matcher is not None and STATE.scorer is not None
        mres = STATE.matcher.match_vector(q_cen, q_scr)
        sres = STATE.scorer.score_vector(q_cen)
        sents = score_sentences(
            clean,
            scorer=STATE.scorer,
            warning_corpus=STATE.warning_corpus,
            warning_vecs=STATE.warning_vecs,
            centering_stats=STATE.stats,
            alpha=STATE.alpha,
            tau_s=STATE.tau_s,
        )
        return {
            "snapshot_mode": False,
            "status": mres["status"],
            "matches": mres["matches"],
            "pair_versions": mres["pair_versions"],
            "scam_scores": sres["scam_scores"],
            "sentences": sents,
            "neighbors": mres["neighbors"],
        }
    except Exception:
        # Auto-degrade cleanly to snapshot response on live API failure
        return {
            "snapshot_mode": True,
            "status": "abstain",
            "matches": [],
            "pair_versions": [],
            "scam_scores": {},
            "sentences": [],
            "neighbors": [],
            "message": "Live Param 2 API unreachable; switched cleanly to Demo snapshot mode.",
        }


@app.post("/api/chat")
def check_chat(req: ChatRequest, request: Request) -> dict:
    _rate_limit(request)
    STATE.ensure_loaded()
    if not STATE.is_live_enabled():
        return {
            "snapshot_mode": True,
            "timeline": [],
            "groups": [],
            "message": "Demo snapshot mode: load the sample chat to inspect timeline and cross-lingual groups.",
        }
    try:
        assert STATE.matcher is not None and STATE.scorer is not None
        res = scan_chat_messages(
            [t[:MAX_TEXT_CHARS] for t in req.texts[:MAX_CHAT_MSGS]],
            matcher=STATE.matcher,
            scorer=STATE.scorer,
            centering_stats=STATE.stats,
            alpha=STATE.alpha,
            tau_c=STATE.tau_c,
            tau_scam=STATE.tau_scam,
        )
        return {"snapshot_mode": False, **res}
    except Exception:
        return {
            "snapshot_mode": True,
            "timeline": [],
            "groups": [],
            "message": "Live Param 2 API unreachable; switched cleanly to Demo snapshot mode.",
        }


if WEB_DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=str(WEB_DIST_DIR), html=True), name="static")
