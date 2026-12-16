"""Rule-based scam_type assignment from data/static/scam_type_rules.yaml (no AI models)."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
RULES_PATH = ROOT / "data" / "static" / "scam_type_rules.yaml"


class ScamTypeClassifier:
    def __init__(self, path: Path = RULES_PATH) -> None:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        self.rules: list[tuple[str, list[re.Pattern[str]]]] = []
        for scam_type, patterns in (raw.get("scam_types") or {}).items():
            compiled = [re.compile(p, re.IGNORECASE | re.UNICODE) for p in patterns]
            self.rules.append((scam_type, compiled))

    def classify(self, text: str, tags: str = "") -> str:
        haystack = f"{tags} {text}".strip()
        for scam_type, patterns in self.rules:
            for pat in patterns:
                if pat.search(haystack):
                    return scam_type
        return "other"
