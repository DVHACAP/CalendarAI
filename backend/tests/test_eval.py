import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "eval"))

from run_eval import build_gate, load_cases, run_case, run_mode  # noqa: E402

from app.settings import Settings  # noqa: E402

CASES = load_cases(ROOT / "eval" / "cases.json")


def _settings(path: Path) -> Settings:
    return Settings(
        database_url=f"sqlite:///{path.as_posix()}",
        calendar_backend="memory",
        seed_dir=str(ROOT / "data" / "seed"),
    )


@pytest.fixture(scope="module")
def scenario_env(tmp_path_factory):
    return build_gate(_settings(tmp_path_factory.mktemp("scenarios") / "eval.db"))


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_scenario(scenario_env, case):
    gate, port = scenario_env
    for mode in ("proposed", "reference"):
        _, failures = run_case(gate, port, case, mode)
        assert failures == [], f"{mode}: {failures}"


def test_annotated_cases(tmp_path):
    cases = CASES
    assert 20 <= len(cases) <= 30
    gate, port = build_gate(_settings(tmp_path / "eval.db"))
    proposed = run_mode(gate, port, cases, "proposed")
    reference = run_mode(gate, port, cases, "reference")
    assert proposed["failures"] == []
    assert reference["failures"] == []
    assert proposed["correct_auto_free"] > 0
    assert proposed["correct_blocks"] > 0
    assert proposed["correct_after_confirm"] > 0
    assert proposed["wrong_executions"] > 0
    assert proposed["hidden_executed"] > 0
    assert proposed["auto_on_overlap"] == 0
    assert proposed["question_on_free"] == 0
    assert reference["correct_auto_free"] == 0
    assert reference["reference_questions"] == sum(1 for case in cases if case["operations"])
