import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from aria_evals import cli
from aria_evals.catalog import validate_catalog

ROOT = Path(__file__).resolve().parents[1]


def fake_engine(monkeypatch):
    monkeypatch.setattr(cli, "engine_identity", lambda engine: {
        "engine_commit": engine["commit"], "engine_version": engine["distribution_version"]})
    monkeypatch.setattr(cli, "provider_contract", lambda: ({"provider-a", "provider-b", "provider-local"}, str.lower))


def fake_runner(monkeypatch, *, missing=False):
    commands = []
    real_run = cli.subprocess.run
    def run(command, **options):
        if command[0] == "git":
            return real_run(command, **options)
        commands.append((command, options))
        path = Path(command[command.index("--report") + 1])
        identifiers = validate_catalog(ROOT)["task_ids"]
        repeat = int(command[command.index("--repeat") + 1]) if "--repeat" in command else 1
        records = [{"task_id": task, "outcome": "fail", "seconds": 0.1}
                   for task in identifiers for _ in range(repeat)]
        path.write_text(json.dumps({"results": records[:-1] if missing else records}))
        return SimpleNamespace(returncode=0 if "--check" in command else 1)
    monkeypatch.setattr(cli.subprocess, "run", run)
    return commands


def test_validate_does_not_import_or_run_engine(monkeypatch):
    monkeypatch.setattr(cli, "engine_identity", lambda _: pytest.fail("validate must be offline"))
    assert cli.main(["--root", str(ROOT), "validate"]) == 0


def test_check_delegates_to_no_model_mode_and_writes_summary(monkeypatch, tmp_path):
    fake_engine(monkeypatch)
    calls = fake_runner(monkeypatch)
    output = tmp_path / "run"
    assert cli.main(["--root", str(ROOT), "check", "--output", str(output)]) == 0
    command, options = calls[0]
    assert "--check" in command and "--model" not in command and "--trajectories" not in command
    assert "-I" in command
    assert "PYTHONPATH" not in options["env"]
    assert json.loads((output / "summary.json").read_text())["performance"] is None


def test_explicit_model_settings_reach_runner(monkeypatch, tmp_path):
    fake_engine(monkeypatch)
    calls = fake_runner(monkeypatch)
    output = tmp_path / "run"
    assert cli.main(["--root", str(ROOT), "run", "--model", "example-model", "--provider", "provider-a",
                     "--repeat", "2", "--solve-timeout", "60", "--output", str(output)]) == 1
    command, options = calls[0]
    assert "--check" not in command and command[command.index("--model") + 1] == "provider-a/example-model"
    assert command[command.index("--repeat") + 1] == "2"
    assert command[command.index("--solve-timeout") + 1] == "60"
    assert options["env"]["ARIA_LLM_PROVIDER"] == "provider-a"
    summary = json.loads((output / "summary.json").read_text())
    assert summary["trials"] == 2 * validate_catalog(ROOT)["task_count"] and summary["performance"]["completion_rate_all_trials"] == 0
    assert summary["context"]["model"] == "provider-a/example-model"


def test_conflicting_model_provider_does_not_run(monkeypatch, tmp_path):
    fake_engine(monkeypatch)
    calls = fake_runner(monkeypatch)
    output = tmp_path / "run"
    assert cli.main(["--root", str(ROOT), "run", "--model", "provider-b/example-model",
                     "--provider", "provider-a", "--output", str(output)]) == 2
    assert not calls and not output.exists()


def test_partial_native_report_cannot_publish_a_full_score(monkeypatch, tmp_path):
    fake_engine(monkeypatch)
    fake_runner(monkeypatch, missing=True)
    output = tmp_path / "run"
    assert cli.main(["--root", str(ROOT), "check", "--output", str(output)]) == 2
    assert not (output / "summary.json").exists()


def test_existing_run_directory_is_preserved(monkeypatch, tmp_path):
    fake_engine(monkeypatch)
    fake_runner(monkeypatch)
    (tmp_path / "marker").write_text("keep")
    assert cli.main(["--root", str(ROOT), "check", "--output", str(tmp_path)]) == 2
    assert (tmp_path / "marker").read_text() == "keep"


@pytest.mark.parametrize("change", ["commit", "version", "origin"])
def test_unpinned_or_shadowed_engine_is_rejected(monkeypatch, tmp_path, change):
    engine = validate_catalog(ROOT)["manifest"]["engine"]
    direct = {"url": "https://github.com/artheras/aria-code.git",
              "vcs_info": {"vcs": "git", "commit_id": engine["commit"]}}
    if change == "commit":
        direct["vcs_info"]["commit_id"] = "0" * 40
    distribution = SimpleNamespace(version="0.0.0" if change == "version" else engine["distribution_version"],
                                   read_text=lambda _: json.dumps(direct),
                                   locate_file=lambda _: tmp_path / "runner.py")
    monkeypatch.setattr(cli.importlib.metadata, "distribution", lambda _: distribution)
    monkeypatch.setattr(cli.importlib.util, "find_spec", lambda _: SimpleNamespace(
        origin=str(tmp_path / ("shadow.py" if change == "origin" else "runner.py"))))
    with pytest.raises(ValueError):
        cli.engine_identity(engine)


def test_doctor_reports_host_status(monkeypatch, capsys):
    fake_engine(monkeypatch)
    monkeypatch.setattr(cli, "find_c_compiler", lambda: "/usr/bin/cc")
    monkeypatch.setattr(cli.importlib.util, "find_spec", lambda _: object())
    assert cli.main(["--root", str(ROOT), "doctor"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ready_for_calibration"] is True
    assert payload["ready_for_engine"] is True
    assert payload["c_compiler"] == "/usr/bin/cc"


def test_missing_c_compiler_blocks_check_and_run_early(monkeypatch, tmp_path):
    fake_engine(monkeypatch)
    calls = fake_runner(monkeypatch)
    monkeypatch.setattr(cli, "find_c_compiler", lambda: None)
    output = tmp_path / "run"
    assert cli.main(["--root", str(ROOT), "check", "--output", str(output)]) == 2
    assert not calls and not output.exists()


def test_diff_command_compares_run_directories(tmp_path, capsys):
    left = tmp_path / "left"
    right = tmp_path / "right"
    left.mkdir()
    right.mkdir()
    base = {
        "schema_version": 1,
        "context": {
            "run_kind": "model_evaluation",
            "catalog_sha256": "abc",
            "engine_commit": "def",
            "model": "provider-a/m1",
            "provider": "provider-a",
            "repeat": 1,
            "solve_timeout_seconds": 900,
        },
        "counts": {"pass": 10, "fail": 20, "invalid": 0, "error": 0},
        "duration_seconds": 100.0,
        "performance": {
            "completion_rate_all_trials": 10 / 30,
            "native_pass_rate_scored_only": 10 / 30,
            "without_engine_suite_overlap": {"trials": 22, "completion_rate_all_trials": 6 / 22},
        },
        "usage": {"reported_trials": 30, "trials": 30, "input_tokens": 1000, "output_tokens": 200, "thinking_tokens": 0},
        "cost_usd": 0.5,
    }
    candidate = json.loads(json.dumps(base))
    candidate["context"]["model"] = "provider-a/m2"
    candidate["counts"] = {"pass": 15, "fail": 15, "invalid": 0, "error": 0}
    candidate["performance"]["completion_rate_all_trials"] = 0.5
    candidate["cost_usd"] = 0.75
    (left / "summary.json").write_text(json.dumps(base))
    (right / "summary.json").write_text(json.dumps(candidate))

    assert cli.main(["diff", str(left), str(right)]) == 0
    diff = json.loads(capsys.readouterr().out)
    assert diff["compatible"] is True
    assert diff["counts_delta"]["pass"] == 5
    assert diff["counts_delta"]["fail"] == -5
    assert diff["cost_usd_delta"] == 0.25

    candidate["context"]["solve_timeout_seconds"] = 600
    (right / "summary.json").write_text(json.dumps(candidate))
    assert cli.main(["diff", str(left), str(right)]) == 0
    diff = json.loads(capsys.readouterr().out)
    assert diff["compatible"] is False
    assert "Solve timeout differs" in diff["compatibility_warnings"]
    assert diff["counts_delta"]["pass"] == 5


def test_leaderboard_command_reads_directory_json(tmp_path, capsys):
    results_dir = tmp_path / "results"
    results_dir.mkdir()
    summary = {
        "schema_version": 1,
        "context": {
            "run_kind": "model_evaluation",
            "model": "example-provider/example-model",
            "provider": "example-provider",
            "repeat": 3,
            "engine_commit": "e5d4d4be2a5e0a07d46091ace5363e74aba05c58",
            "catalog_sha256": "d44056f348d0efd3ca7bcf5a90df954dfb25b8232a6fd744534517b3de426351",
        },
        "counts": {"pass": 27, "fail": 3, "invalid": 0, "error": 0},
        "errors": {"timed_out": 0, "other": 0},
        "performance": {
            "completion_rate_all_trials": 0.9,
            "native_pass_rate_scored_only": 0.9,
            "without_engine_suite_overlap": {"trials": 22, "completion_rate_all_trials": 0.863636},
        },
        "cost_usd": 0.42,
    }
    (results_dir / "example-run.json").write_text(json.dumps(summary))
    assert cli.main(["leaderboard", str(results_dir), "--format", "json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 1
    assert rows[0]["model"] == "example-provider/example-model"
    assert rows[0]["completion_rate_all_trials"] == 0.9


def test_leaderboard_reads_completed_child_runs_without_duplicate_paths(tmp_path, capsys):
    runs = tmp_path / "runs"
    for name, score in [("one", 0.4), ("two", 0.8)]:
        run = runs / name
        run.mkdir(parents=True)
        (run / "native.json").write_text('{"results": []}')
        (run / "summary.json").write_text(json.dumps({
            "schema_version": 1,
            "context": {"run_kind": "model_evaluation", "model": name},
            "counts": {},
            "performance": {"completion_rate_all_trials": score},
        }))
    incomplete = runs / "incomplete"
    incomplete.mkdir()
    (incomplete / "manifest.json").write_text("{}")
    one_summary = runs / "one" / "summary.json"
    assert cli.main(["leaderboard", str(runs), str(one_summary), "--format", "json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [row["model"] for row in rows] == ["two", "one"]
