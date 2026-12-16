"""Tests for server/app.py snapshot fallback and API safety."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from server.app import app

ROOT = Path(__file__).resolve().parents[1]


def test_health_and_snapshot_fallback(monkeypatch) -> None:
    monkeypatch.setenv("SNAPSHOT_MODE", "1")
    client = TestClient(app)

    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["snapshot_mode"] is True

    samples = json.loads((ROOT / "web" / "public" / "data" / "samples.json").read_text(encoding="utf-8"))
    r1 = client.post("/api/check", json={"text": samples[0]["text"]})
    assert r1.status_code == 200
    assert r1.json()["snapshot_mode"] is True
    assert r1.json()["status"] == samples[0]["result"]["status"]

    r2 = client.post("/api/check", json={"text": "Some unknown forward with 9876543210"})
    assert r2.status_code == 200
    assert r2.json()["snapshot_mode"] is True
    assert r2.json()["status"] == "abstain"

    r3 = client.post("/api/chat", json={"texts": ["hello world"]})
    assert r3.status_code == 200
    assert r3.json()["snapshot_mode"] is True
