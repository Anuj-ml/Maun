"""Unit tests for script detection and audit_models."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from pipeline.maun.script import script_of

ROOT = Path(__file__).resolve().parents[1]


def test_script_of_indic_scripts() -> None:
    assert script_of("आपका केवाईसी अपडेट करें वरना खाता बंद होगा") == "devanagari"
    assert script_of("KYC अपडेट करें वरना खाता बंद होगा") == "devanagari"
    assert script_of("உங்கள் வங்கி கணக்கு முடக்கப்படும்") == "tamil"
    assert script_of("আপনার ব্যাংক অ্যাকাউন্ট বন্ধ হয়ে যাবে") == "bengali"
    assert script_of("તમારું બેંક ખાતું બંધ થશે") == "gujarati"
    assert script_of("ଆପଣଙ୍କ ବ୍ୟାଙ୍କ ଖାତା ବନ୍ଦ ହୋଇଯିବ") == "odia"
    assert script_of("ਤੁਹਾਡਾ ਬੈਂਕ ਖਾਤਾ ਬੰਦ ਹੋ ਜਾਵੇਗਾ") == "gurmukhi"
    assert script_of("మీ బ్యాంకు ఖాతా నిలిపివేయబడుతుంది") == "telugu"
    assert script_of("ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಖಾತೆ ಸ್ಥಗಿತಗೊಳ್ಳಲಿದೆ") == "kannada"
    assert script_of("നിങ്ങളുടെ ബാങ്ക് അക്കൗണ്ട് ബ്ലോക്ക് ചെയ്യും") == "malayalam"
    assert script_of("آپ کا بینک اکاؤنٹ بند ہو جائے گا") == "arabic"
    assert script_of("ᱜᱟᱯᱟ ᱫᱚ ᱪᱮᱫᱽ ᱡᱚᱛᱚ ᱥᱠᱩᱞ ᱵᱚᱸᱫᱜᱤᱭᱟ") == "olchiki"
    assert script_of("Your KYC will expire today") == "latin"


def test_script_of_mixed() -> None:
    assert script_of("Your bank account will be closed कृपया तुरंत अपडेट करें अभी") == "mixed"


def test_audit_models_catches_forbidden_import(tmp_path: Path) -> None:
    bad_file = ROOT / "tests" / "_tmp_forbidden_test_file.py"
    try:
        bad_file.write_text("import torch\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "audit_models.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        assert proc.returncode != 0
        assert "torch" in proc.stderr
    finally:
        if bad_file.exists():
            bad_file.unlink()
