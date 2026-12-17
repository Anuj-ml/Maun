#!/usr/bin/env python3
"""Render README.md evaluation & API-ledger tables directly from eval.json, ledger.json, and COVERAGE.md."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "web" / "public" / "data" / "eval.json"
LEDGER_PATH = ROOT / "web" / "public" / "data" / "ledger.json"
COVERAGE_PATH = ROOT / "data" / "processed" / "COVERAGE.md"
README_PATH = ROOT / "README.md"

START_MARKER = "<!-- AUTO-GENERATED-TABLES:START -->"
END_MARKER = "<!-- AUTO-GENERATED-TABLES:END -->"


def render_tables() -> str:
    eval_data = json.loads(EVAL_PATH.read_text(encoding="utf-8")) if EVAL_PATH.exists() else {}
    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8")) if LEDGER_PATH.exists() else {"total_calls": 0, "total_texts": 0, "by_purpose": []}
    cov_lines = COVERAGE_PATH.read_text(encoding="utf-8").splitlines() if COVERAGE_PATH.exists() else []

    e1 = eval_data.get("E1", {})
    e2 = eval_data.get("E2", {})
    e3 = eval_data.get("E3", {})
    e4 = eval_data.get("E4", {})
    e6 = eval_data.get("E6", {})
    e8 = eval_data.get("E8", {})

    lines = [
        START_MARKER,
        "### Model Call Ledger (`data/ledger/api_calls.jsonl`)",
        "",
        f"Total API calls: **{ledger.get('total_calls', 0)}** · Total texts embedded: **{ledger.get('total_texts', 0)}**",
        "",
        "| Purpose | Calls | Texts | Dims | Instruction |",
        "|---|---:|---:|---:|---|",
    ]
    for row in ledger.get("by_purpose", []):
        inst = row.get("instruction") or "—"
        lines.append(f"| `{row['purpose']}` | {row['n_calls']} | {row['n_texts']} | {row['dims']} | {inst} |")
    if not ledger.get("by_purpose"):
        lines.append("| _(none yet)_ | 0 | 0 | — | — |")

    lines.extend([
        "",
        "### Evaluation Summary (`web/public/data/eval.json`)",
        "",
        "| Task | Metric | Raw / Baseline | Centered / Ours | n |",
        "|---|---|---:|---:|---:|",
        f"| E1 Cross-lingual retrieval | Recall@5 (95% CI) | {e1.get('recall_at_5_raw', 0)} {e1.get('recall_at_5_raw_ci', [])} | {e1.get('recall_at_5_centered', 0)} {e1.get('recall_at_5_centered_ci', [])} | {e1.get('n', 0)} |",
        f"| E1 Cross-lingual retrieval | MRR | {e1.get('mrr_raw', 0)} | {e1.get('mrr_centered', 0)} | {e1.get('n', 0)} |",
        f"| E2 Abstention | Precision / Coverage | — | {e2.get('precision', 0)} / {e2.get('coverage', 0)} | {e2.get('n', 0)} |",
        f"| E3 Scam intent | AUROC (Centroid vs kNN) | {e3.get('auroc_centroid', 0)} | {e3.get('auroc_knn', 0)} | {e3.get('n', 0)} |",
        *(
            [f"| E3 Scam intent (instruction) | AUROC (Intent instruction) | {e3.get('auroc_centroid', 0)} | {e3.get('auroc_instruction')} | {e3.get('n', 0)} |"]
            if e3.get("auroc_instruction") is not None
            else []
        ),
        f"| E4 Language collapse | Language Purity@10 | {e4.get('purity_at_10_raw', 0)} | {e4.get('purity_at_10_centered', 0)} | {e4.get('n', 0)} |",
        f"| E6 Chat scan (constructed) | Precision / Recall | — | {e6.get('precision', 0)} / {e6.get('recall', 0)} | {e6.get('n', 0)} |",
        f"| E8 Romanized slice (constructed) | Recall@5 (Δ vs clean) | {e1.get('recall_at_5_centered', 0)} | {e8.get('romanized_recall_at_5', 0)} ({e8.get('romanized_delta_recall5', 0):+}) | {e8.get('n_romanized_constructed', 0)} |",
        "",
    ])
    if e1.get("dims_sweep"):
        lines.extend([
            "### Matryoshka Dimension Sweep (`E1`, centered)",
            "",
            "| Dims | Recall@5 | MRR | FP16 Vector Size (MB) |",
            "|---:|---:|---:|---:|",
        ])
        for row in e1["dims_sweep"]:
            lines.append(f"| {row['dims']} | {row['recall_at_5']} | {row['mrr']} | {row['payload_mb_fp16']} |")
        lines.append("")
    lines.extend([
        "### Corpus Coverage (`data/processed/COVERAGE.md`)",
        "",
    ])
    lines.extend(cov_lines)
    lines.append(END_MARKER)
    return "\n".join(lines)


def main() -> int:
    block = render_tables()
    if not README_PATH.exists():
        README_PATH.write_text(f"# Maun\n\n{block}\n", encoding="utf-8")
        return 0
    txt = README_PATH.read_text(encoding="utf-8")
    if START_MARKER in txt and END_MARKER in txt:
        pre = txt.split(START_MARKER, 1)[0]
        post = txt.split(END_MARKER, 1)[1]
        README_PATH.write_text(pre + block + post, encoding="utf-8")
    else:
        README_PATH.write_text(txt.rstrip() + "\n\n" + block + "\n", encoding="utf-8")
    print("Updated README.md tables from eval.json, ledger.json, and COVERAGE.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
