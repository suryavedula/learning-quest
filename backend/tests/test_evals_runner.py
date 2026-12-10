import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "evals"))

from app.coach.llm import FakeLLM  # noqa: E402
from run_evals import load_cases, score  # noqa: E402


def test_cases_file_has_10_clear_10_fuzzy():
    cases = load_cases()
    assert len(cases) == 20
    assert sum(c["expected"] == "clear" for c in cases) == 10


def test_score_counts_agreement_and_fallbacks():
    cases = [{"concept": "a", "explanation": "x", "expected": "clear"},
             {"concept": "b", "explanation": "y", "expected": "fuzzy"},
             {"concept": "c", "explanation": "z", "expected": "fuzzy"}]
    llm = FakeLLM([{"rating": "clear", "follow_up": None}, {"rating": "clear", "follow_up": None}])
    result = score(llm, cases)
    assert result["agree"] == 1 and result["total"] == 3 and result["errors"] == 1
    assert json.dumps(result)  # serialisable
