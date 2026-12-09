import json

import pytest

from aria_evals.workflow_result import evaluate, main


def summary(passed, failed, errors, timeouts=0, invalid=0):
    return {
        "schema_version": 1,
        "counts": {"pass": passed, "fail": failed, "invalid": invalid, "error": errors},
        "trials": passed + failed + invalid + errors,
        "errors": {"timed_out": timeouts, "other": errors - timeouts},
        "performance": {"scored_trials": passed + failed},
    }


@pytest.mark.parametrize(("stats", "runner_exit", "strict", "expected"), [
    ((1, 0, 0), 0, True, 0),
    ((2, 4, 3), 1, False, 0),
    ((0, 1, 0), 1, False, 0),
    ((2, 4, 3), 1, True, 1),
    ((2, 4, 3), 0, True, 1),
    ((1, 0, 1), 0, True, 1),
    ((1, 0, 0, 0, 1), 0, True, 1),
    ((2, 4, 3), 0, False, 0),
    ((0, 0, 3), 1, False, 1),
    ((0, 0, 0, 0, 3), 0, False, 1),
    ((2, 4, 3), 2, False, 2),
])
def test_gate_preserves_scored_and_strict_semantics(stats, runner_exit, strict, expected):
    code, _, counts = evaluate(summary(*stats), runner_exit, strict)
    assert code == expected
    if runner_exit < 2:
        assert counts["scored"] == sum(stats[:2])


@pytest.mark.parametrize("runner_exit", [0, 1, 2])
def test_no_report_never_succeeds(runner_exit):
    assert evaluate(None, runner_exit, False)[0] != 0


def test_inconsistent_counts_fail():
    report = summary(0, 0, 3)
    report["performance"]["scored_trials"] = 1
    assert evaluate(report, 0, False)[0] == 1


def test_cli_writes_only_fixed_diagnosis_and_numeric_counts(tmp_path, capsys):
    path = tmp_path / "summary.json"
    step = tmp_path / "step.md"
    report = summary(0, 0, 2, 1)
    report["error_detail"] = "DO_NOT_PUBLISH"
    report["context"] = {"model": "DO_NOT_PUBLISH"}
    path.write_text(json.dumps(report))
    assert main(["--summary", str(path), "--runner-exit", "1", "--require-all-pass", "false",
                 "--step-summary", str(step)]) == 1
    body = step.read_text()
    assert "No scored trials" in body
    assert "- timed_out: 1" in body and "- other_error: 1" in body
    assert "DO_NOT_PUBLISH" not in body + capsys.readouterr().err
