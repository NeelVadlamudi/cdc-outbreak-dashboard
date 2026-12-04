#!/usr/bin/env python3
"""Check a comparable Ask evaluation against the release baseline.

Ordinary CI may skip when no artifact is supplied. An explicit artifact or
--require-artifact makes missing, malformed, or incomparable evidence fail.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.nightly_status import (  # noqa: E402
    DROP_POINTS,
    HIGHER_IS_BETTER,
    LOWER_IS_BETTER,
    score_drops,
)

DEFAULT_CI_ARTIFACT = ROOT / "evals" / "ci_eval_result.json"
METRICS = (*HIGHER_IS_BETTER, *LOWER_IS_BETTER)


def load(path: Path, label: str) -> dict:
    result = json.loads(path.read_text())
    if not isinstance(result, dict):
        raise ValueError(f"{label}: expected a JSON object")
    return result


def checked_summary(document: dict, label: str) -> dict:
    summary = document.get("summary")
    if not isinstance(summary, dict):
        raise ValueError(f"{label}: missing summary")
    if not isinstance(document.get("model"), str) or not document["model"].strip():
        raise ValueError(f"{label}: missing model")
    if not isinstance(summary.get("question_set"), str) or not summary["question_set"].strip():
        raise ValueError(f"{label}: missing question_set")
    if type(summary.get("questions")) is not int or summary["questions"] <= 0:
        raise ValueError(f"{label}: invalid question count")
    for metric in METRICS:
        value = summary.get(metric)
        if type(value) not in (int, float) or not 0 <= value <= 100:
            raise ValueError(f"{label}: {metric} must be a percentage from 0 to 100")
    return summary


def compare(result: dict, baseline: dict) -> dict:
    observed = checked_summary(result, "evaluation")
    reference = checked_summary(baseline, "baseline")
    if result["model"] != baseline["model"]:
        raise ValueError("model mismatch; use a reviewed baseline for this model")
    for key in ("question_set", "questions"):
        if observed[key] != reference[key]:
            raise ValueError(f"{key} mismatch; rerun the complete baseline suite")
    return {
        "model": result["model"],
        "question_set": observed["question_set"],
        "questions": observed["questions"],
        "evaluation_date": result.get("date"),
        "baseline_date": baseline.get("date"),
        "max_regression_points": DROP_POINTS,
        "metrics": {key: {"value": observed[key], "baseline": reference[key]} for key in METRICS},
        "drops": score_drops(observed, reference),
    }


def resolve_artifact(explicit: Path | None) -> Path | None:
    if explicit is not None:
        return explicit
    env = os.environ.get("EVAL_RESULT_PATH")
    if env:
        return Path(env)
    return DEFAULT_CI_ARTIFACT if DEFAULT_CI_ARTIFACT.exists() else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=ROOT / "evals" / "baseline.json")
    parser.add_argument("--eval-result", type=Path)
    parser.add_argument("--require-artifact", action="store_true", help="Fail when no eval artifact is supplied.")
    args = parser.parse_args()
    result_path = resolve_artifact(args.eval_result)
    if result_path is None and not args.require_artifact:
        print("SKIP: no Ask evaluation artifact supplied; no release-quality result")
        return 0
    try:
        if result_path is None:
            raise ValueError("no Ask evaluation artifact supplied")
        report = compare(load(result_path, "evaluation"), load(args.baseline, "baseline"))
    except (OSError, ValueError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1

    print(json.dumps({"artifact": str(result_path), **report}))
    for drop in report["drops"]:
        print(
            f"FAIL: {drop['metric']} {drop['value']} vs baseline {drop['baseline']} ({drop['change']:+} pts)",
            file=sys.stderr,
        )
    if report["drops"]:
        return 1
    print("Ask answer-quality gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
