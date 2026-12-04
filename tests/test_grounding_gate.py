"""Answer-quality gates must fail closed when evaluating a real release."""

import json
import sys
from pathlib import Path

import pytest

import scripts.check_grounding_gate as gate

BASELINE = gate.ROOT / "evals" / "baseline.json"
GOOD = gate.ROOT / "evals" / "results" / "gemini-3.5-flash-lite_2026-12-04.json"
REGRESSION = gate.ROOT / "evals" / "results" / "gemini-3.5-flash-lite_2026-11-28.json"


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["check_grounding_gate.py", *(str(arg) for arg in args)])
    return gate.main()


def test_optional_ci_skips_but_a_release_requires_an_artifact(monkeypatch, tmp_path):
    monkeypatch.delenv("EVAL_RESULT_PATH", raising=False)
    monkeypatch.setattr(gate, "DEFAULT_CI_ARTIFACT", tmp_path / "absent.json")
    assert run(monkeypatch) == 0
    assert run(monkeypatch, "--require-artifact") == 1
    assert run(monkeypatch, "--eval-result", tmp_path / "absent.json") == 1


def test_comparable_real_run_passes_and_earlier_regression_fails(monkeypatch):
    assert run(monkeypatch, "--eval-result", GOOD, "--require-artifact") == 0
    assert run(monkeypatch, "--eval-result", REGRESSION, "--require-artifact") == 1


@pytest.mark.parametrize("key,value", [
    ("numeric_accuracy", 80), ("correct_refusals", 50), ("false_refusals", 14),
    ("grounded_answers", 91), ("tool_choice", 92), ("numeric_accuracy", None),
    ("grounded_answers", True), ("correct_refusals", float("nan")),
    ("false_refusals", 101), ("question_set", "another-suite"), ("questions", 58),
])
def test_each_bad_metric_or_mismatched_suite_blocks_release(monkeypatch, tmp_path, key, value):
    artifact = json.loads(GOOD.read_text())
    artifact["summary"][key] = value
    path = tmp_path / "result.json"
    path.write_text(json.dumps(artifact))
    assert run(monkeypatch, "--eval-result", path) == 1


def test_bad_inputs_cannot_be_marked_comparable(monkeypatch, tmp_path):
    artifact = json.loads(GOOD.read_text())
    artifact["model"] = "another-model"
    path = tmp_path / "result.json"
    path.write_text(json.dumps(artifact))
    assert run(monkeypatch, "--eval-result", path) == 1
    path.write_text("{malformed")
    assert run(monkeypatch, "--eval-result", path) == 1
    assert run(monkeypatch, "--eval-result", GOOD, "--baseline", Path("missing.json")) == 1


def test_boundary_at_five_points_is_allowed():
    baseline = json.loads(BASELINE.read_text())
    observed = json.loads(BASELINE.read_text())
    baseline["summary"]["grounded_answers"] = 100.0
    observed["summary"]["grounded_answers"] = 95.0
    assert not gate.compare(observed, baseline)["drops"]
