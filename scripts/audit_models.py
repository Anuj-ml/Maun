#!/usr/bin/env python3
"""Audit tracked/project files for forbidden AI models, banned endpoints, and leaked secrets.

Exits non-zero if any violation is found outside docs/.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_MODULES = {
    "openai",
    "anthropic",
    "google.generativeai",
    "google.genai",
    "groq",
    "together",
    "mistralai",
    "cohere",
    "voyageai",
    "transformers",
    "sentence_transformers",
    "torch",
    "tensorflow",
    "keras",
    "jax",
    "flax",
    "fasttext",
    "langdetect",
    "langid",
    "lingua",
    "pycld2",
    "pycld3",
    "googletrans",
    "deep_translator",
    "argostranslate",
    "whisper",
    "faster_whisper",
    "pytesseract",
    "easyocr",
    "paddleocr",
    "huggingface_hub",
    "FlagEmbedding",
}

FORBIDDEN_STRINGS = [
    r"/v1/rerank",
    r"/v1/score",
    r"/v1/chat/completions",
    r"/v1/completions",
]

SECRET_PATTERNS = [
    re.compile(r"(?<![A-Za-z0-9_-])sk-(?=.*[A-Z0-9])[A-Za-z0-9_-]{16,}"),
    re.compile(r"PARAM2_API_KEY\s*=\s*['\"]?[A-Za-z0-9_-]{8,}"),
]

SKIP_DIRS = {".git", "node_modules", "web/dist", ".venv", "venv", "data/raw", "data/vectors/cache", "__pycache__"}
SELF_PATH = Path(__file__).resolve()


def iter_project_files() -> list[Path]:
    """Return tracked + untracked-non-ignored source files outside docs/."""
    try:
        out = subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        paths = [ROOT / line.strip() for line in out.splitlines() if line.strip()]
    except Exception:
        paths = [p for p in ROOT.rglob("*") if p.is_file()]

    files: list[Path] = []
    for p in paths:
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith("docs/") or rel == ".env":
            continue
        if any(part in SKIP_DIRS or rel.startswith(d + "/") for part in p.parts for d in SKIP_DIRS):
            continue
        files.append(p)
    return files


def check_python_ast(path: Path, text: str) -> list[str]:
    violations: list[str] = []
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return [f"{path.relative_to(ROOT)}: SyntaxError: {exc}"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                if alias.name in FORBIDDEN_MODULES or top in FORBIDDEN_MODULES:
                    violations.append(
                        f"{path.relative_to(ROOT)}:{node.lineno}: forbidden import '{alias.name}'"
                    )
        elif isinstance(node, ast.ImportFrom) and node.module:
            top = node.module.split(".")[0]
            if node.module in FORBIDDEN_MODULES or top in FORBIDDEN_MODULES:
                violations.append(
                    f"{path.relative_to(ROOT)}:{node.lineno}: forbidden import from '{node.module}'"
                )
    return violations


def check_file(path: Path) -> list[str]:
    if path.resolve() == SELF_PATH:
        return []
    rel = path.relative_to(ROOT).as_posix()
    # Skip binary files
    if path.suffix.lower() in {".npy", ".npz", ".png", ".jpg", ".jpeg", ".webp", ".woff2", ".ttf", ".ico", ".pdf"}:
        return []

    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception as exc:
        return [f"{rel}: failed to read ({exc})"]

    violations: list[str] = []
    if path.suffix == ".py":
        violations.extend(check_python_ast(path, text))

    # Skip test_audit_models itself if checking strings, or keep test fixtures under tests/ safe
    for pat in FORBIDDEN_STRINGS:
        if re.search(pat, text):
            violations.append(f"{rel}: forbidden endpoint string matching '{pat}'")

    for pat in SECRET_PATTERNS:
        if pat.search(text):
            violations.append(f"{rel}: potential API secret leaked matching '{pat.pattern}'")

    # Single choke-point check for /v1/embeddings outside embed.py and config/test/docs
    if "/v1/embeddings" in text and rel not in {
        "pipeline/maun/embed.py",
        "configs/features.yaml",
        "scripts/probe_api.py",
    } and not rel.startswith("tests/"):
        violations.append(f"{rel}: '/v1/embeddings' referenced outside pipeline/maun/embed.py")

    return violations


def main() -> int:
    # Check .env is not tracked in git index
    try:
        tracked = subprocess.check_output(["git", "ls-files", ".env"], cwd=ROOT, text=True).strip()
        if tracked:
            print("AUDIT FAIL: .env is tracked in git!", file=sys.stderr)
            return 1
    except Exception:
        pass

    all_violations: list[str] = []
    for p in iter_project_files():
        all_violations.extend(check_file(p))

    if all_violations:
        print("AUDIT FAIL — violations found:", file=sys.stderr)
        for v in all_violations:
            print(f"  - {v}", file=sys.stderr)
        return 1

    print(f"AUDIT PASS — checked {len(iter_project_files())} files, 0 violations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
