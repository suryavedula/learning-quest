"""Measure how often the coach's clear/fuzzy rating agrees with hand labels.

Usage (from repo root, with OPENAI_API_KEY set):
    python evals/run_evals.py --model <openai-model>
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "backend"))

from app.coach.service import rate_explanation  # noqa: E402

TARGET = 0.85


def load_cases(path: Path = ROOT / "rate_explanation.jsonl") -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def score(llm, cases: list[dict]) -> dict:
    rows, agree, errors = [], 0, 0
    for c in cases:
        got = rate_explanation(llm, c["concept"], c["explanation"])["rating"]
        errors += got is None
        agree += got == c["expected"]
        rows.append({**c, "got": got})
    return {"agree": agree, "total": len(cases), "errors": errors,
            "accuracy": agree / len(cases) if cases else 0.0, "rows": rows}


def main() -> None:
    import os

    from app.coach.llm import OpenAILLM

    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    args = ap.parse_args()
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        sys.exit("Set OPENAI_API_KEY first.")
    result = score(OpenAILLM(key, args.model), load_cases())
    out = ROOT / "results" / f"{date.today()}-{args.model}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, indent=2))
    print(f"accuracy {result['accuracy']:.0%} ({result['agree']}/{result['total']}), errors {result['errors']}")
    print("PASS" if result["accuracy"] >= TARGET else f"BELOW TARGET {TARGET:.0%}: tune app/coach/prompts.py")


if __name__ == "__main__":
    main()
