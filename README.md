# Aria Evals

English | [简体中文](README_CN.md)

Public evaluation examples and reproducible run records for [Aria Code](https://github.com/artheras/aria-code).

This repository contains 30 original, synthetic public tasks. Each has an executable grader that stays hidden while the agent works, a reference solution, and deliberately incorrect solutions used to calibrate that grader.

| Group | Tasks | What the answer is | How it is judged |
|---|---|---|---|
| Demonstrations | 3 | a text artifact | exact checks (maze route, bracket repair, word histogram) |
| Coding, finance, logistics | 12 | a text or CSV artifact | exact expected output |
| Firmware | 5 | a C99 source file implementing a given header | compiled with the system C compiler against a hidden test harness |
| Control | 5 | a Python controller for a MuJoCo model | simulated; the grader checks stability, limits and targets, sometimes under pushes the controller is not told about |
| 3D | 5 | an OBJ mesh | geometry: closed, consistently wound, outward, dimensions, topology, volume |

These examples are small, public, and available to contributors. They do not establish performance on unseen tasks.

The physical-AI groups need more than pytest where they are graded: `numpy`, `mujoco` and `trimesh` (installed by the `dev` extra) and a C compiler (`cc`, `gcc` or `clang`). A task whose Python requirements are missing is reported by the engine as `error` and excluded from the score. The engine's `requires` field only names importable Python modules, so it cannot declare the compiler: firmware tasks carry the tag `requires-c-compiler` instead, and on a machine without one their grader exits 127. The pinned engine ([aria-code#265](https://github.com/artheras/aria-code/pull/265)) treats 125/126/127 as "could not run" only when a program named on the verify command line is really missing; a 127 from inside the check becomes `fail`, so a controller or grader cannot turn a failure into an unscored error. A firmware task on a machine without a C compiler therefore scores `fail`: run the firmware tasks only where `cc`, `gcc` or `clang` is installed (the GitHub runners have one) or leave out the `requires-c-compiler` tag, until the engine can declare a required program.

Eight tasks are tagged `overlaps-engine-suite` because Aria Code's own evaluation suites contain close relatives of them, which the product may have been tuned against: `max-drawdown-v1`, `fifo-realized-gains-v1`, `dock-door-schedule-v1`, `billable-weight-charges-v1`, `reorder-plan-v1`, `serpentine-pick-path-v1`, `loan-amortization-v1` and `portfolio-weights-v1`. Summaries report completion with and without them; see [how the repositories work together](docs/collaboration.md#tasks-that-overlap-the-engines-own-suites).

## Browser workflow evidence (offline)

The [browser grader](browser/README.md) checks independently recorded save,
reload, and visitor-view evidence. It is not included in the 30-task catalog,
does not invoke a model, and does not report a browser completion score without
actual browser-side evidence. Keep run traces local and use synthetic fixtures.

## How grading is isolated

Each grader runs inside the agent's workspace after the agent's turn, so nothing the agent leaves there may influence it. Every task verifies with

```
{python} -I -m pytest -q --noconftest -p no:cacheprovider --import-mode=importlib -c /dev/null <grader>
```

`-I` keeps the workspace and `PYTHON*` variables off the interpreter's path, so a planted `pytest.py` or `sitecustomize.py` is never imported; `--import-mode=importlib` stops pytest from inserting the workspace into `sys.path`, where a planted `numpy.py` would shadow the real module; `-c /dev/null` ignores any `pytest.ini`, `pyproject.toml`, `tox.ini` or `setup.cfg` in the workspace; `--noconftest` ignores `conftest.py`. `aria-evals validate` accepts no other form. The command assumes a POSIX host. The control graders never import the submitted `controller.py`: it runs in a separate `-I` interpreter that receives `(t, qpos, qvel)` and returns commands, while the simulation and all assertions stay in the grader's process. A controller process that exits early, with any status, fails. The calibration tests plant each of these hacks and require a failing grade. Rejecting planted files outright (`conftest.py`, pytest configuration, `sitecustomize.py`, `*.pth`, and modules shadowing pytest or the standard library, unless a task lists them in `allow_new`) and isolating `HOME` per attempt are engine responsibilities, in force since the pin moved to the revision that merges aria-code#265. That rule does not cover a planted `numpy.py` or `mujoco.py`, which the verify command above handles.

## Get started

Use Python 3.12 or 3.13 and run commands from this repository's root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
aria-evals doctor
aria-evals validate
python -m pytest -q tests
```

The grader calibration tests cover missing answers, correct reference answers, incorrect answers, input tampering, output symlinks, files planted in the workspace, and controllers that exit early or patch the grader. Reference solvers are public test utilities, not model-generated solutions.

To run validation and calibration in a reproducible POSIX container (with Python 3.12, `gcc`, `mujoco`, and `trimesh`):

```bash
docker build -t aria-evals .
docker run --rm aria-evals
```

Pass `--build-arg INSTALL_RUNNER=1` to include the pinned engine in the image.

To exercise the official Aria evaluation engine without a model call:

```bash
python -m pip install -e '.[dev,runner]'
aria-evals check --output runs/preflight
```

`check` delegates to the engine's no-op solver. Every unfinished task must produce the native outcome `fail`; that expected result makes the preflight succeed. It confirms that an empty answer cannot pass. It does not evaluate a model.

## Run a model later

Set the provider credentials locally using Aria Code's supported configuration. Keep credentials outside this repository and do not paste them into issues, reports, or chat. An explicit `run` starts model calls and may incur provider charges:

```bash
aria-evals run \
  --model YOUR_MODEL \
  --provider YOUR_PROVIDER \
  --repeat 3 \
  --solve-timeout 900 \
  --output runs/model
```

Each output directory must be new. Omitting `--output` selects a unique directory under `runs/`. Generated records include the run manifest, completion record, native output, and an aggregate publication summary. `runs/` is ignored by Git. Review any generated file before sharing it; native output can contain task details and logs. Compare two runs with `aria-evals diff runs/baseline runs/model`. Use `aria-evals leaderboard runs/` to summarize completed run folders directly. It reads each immediate child folder with a `summary.json`, skips unfinished children, and lists a summary only once even if its path is also passed explicitly. See [task anatomy and output schema](docs/task-anatomy.md) for fixture layout and `summary.json` fields.

The wrapper normalizes provider aliases and passes an explicit `provider/model` identifier to Aria. If your model already has a provider prefix, it must agree with `--provider`. For example, `--provider openai --model YOUR_MODEL` is recorded and invoked as `openai/YOUR_MODEL`.

The summary records `pass`, `fail`, `invalid`, and `error` counts, with errors split into `timed_out` (the agent hit `--solve-timeout`: flagged `timed_out` by newer engines, exit 124 on the pinned one) and `other`. A model run's `performance` leads with `completion_rate_all_trials`, passes over every returned trial, and lists the unscored trials (timed out, other error, invalid) before the engine's `native_pass_rate_scored_only`. The scored-only rate leaves out timeouts and errors, so an agent that times out on tasks it would fail raises it; quote it only next to the completion rate and the unscored counts. `without_engine_suite_overlap` repeats the completion rate without the tasks tagged `overlaps-engine-suite`. Preflight summaries have no performance score. Usage and cost are `null` when unavailable; they are not assumed to be zero.

## Run a model on GitHub instead of a laptop

**Actions → Model evaluation → Run workflow** runs the suite on a GitHub runner, which avoids one machine's flaky connection to a provider. It is started by hand only and spends provider credit. First add the provider's key as a repository secret (`OPENAI_API_KEY`, `DEEPSEEK_API_KEY`, `GOOGLE_API_KEY` or `ANTHROPIC_API_KEY`); a missing key stops the run before any task starts. The job runs the model-free preflight first, then the suite, and keeps `summary.json` as an artifact for 90 days.

The Actions job summary shows only aggregate counts and the workflow's decision.
By default it accepts a valid report with at least one scored trial (pass or
fail); this is not a claim that every task passed. A runner error, missing or
invalid report, or zero scored trials fails the job. Set `require_all_pass` to
require every trial to pass and the runner to exit successfully. Timeouts
are shown separately; other unscored errors are not automatically attributed to
the provider. The artifact retains the publication summary and manifest only,
not raw per-task output.

## Usage and cost

When the pinned engine reports token usage, `summary.json` includes `usage`: input, output and thinking tokens, with `reported_trials` and `trials`. Totals cover only the trials that reported usage, so 12 of 30 is not the cost of the run. Trials with no report leave usage `null`, never zero, and an aggregate whose token counts are all zero is treated as no report. The pinned engine does not count a trial's all-zero record towards `reported_trials`.

A cost appears only with `--prices FILE`, a dated price table you supply:

```json
{"as_of": "2026-10-21", "source": "https://the-provider's-pricing-page", "currency": "USD",
 "per_million_tokens": {"input": 0.0, "output": 0.0, "thinking": 0.0}}
```

`thinking` defaults to the output rate. The table is read before the run starts, and its date and source are copied into `cost_basis`, because prices change and differ by account. `cost_usd` is set only when every trial reported usage. Otherwise it stays `null` and `cost_usd_partial` prices the trials that did report, with `cost_basis.covers_trials` and `of_trials` saying how many; it is a lower bound, not the cost of the run. In the workflow, a table at `prices/<provider>.json` is used if present. The repository ships no live prices (none have been verified here); copy [`prices/examples/template.json`](prices/examples/template.json) to get started.

## Reproducibility and scope

[`registry.json`](registry.json) pins the engine to Aria Code commit [`e5d4d4be2a5e0a07d46091ace5363e74aba05c58`](https://github.com/artheras/aria-code/tree/e5d4d4be2a5e0a07d46091ace5363e74aba05c58), the revision that merges [aria-code#265](https://github.com/artheras/aria-code/pull/265). The wrapper checks the installed engine's source identity. It reports distribution version `0.165.0`, because Aria Code only bumps its version when it publishes; the commit, not the version string, is the identity. Besides per-task token usage and DeepSeek tool support from the previous pin, this engine rejects attempts that plant files which change how the check runs (unless a task lists them in `allow_new`), scores exit 125/126/127 as `fail` unless a program is really missing, flags timeouts, gives each attempt its own `HOME`, and no longer counts all-zero usage as reported. Results recorded on earlier revisions are not comparable.

Use the `runner` extra above to install that immutable Git revision. A different engine revision needs an explicit registry update and renewed validation.

The catalog content digest, catalog revision, engine revision, model settings, and run kind travel with the results. Compare scores only when the tasks, grader behavior, engine, and evaluation settings are compatible. The `diff` command marks summaries incompatible when the catalog digest, engine revision, run kind, repeat count, or solve timeout differs or lacks valid metadata; reported deltas are descriptive in that case. Public task exposure and this suite's small size limit the conclusions a score can support.

Aria Code owns the agent and evaluation engine. This repository owns public tasks, calibration, and aggregate reporting. The private holdout repository retains confidential tasks and grading materials. See [how the repositories work together](docs/collaboration.md) and the [contribution guide](CONTRIBUTING.md).

The `Proof` workflow runs on pull requests and on pushes to `main`. It performs offline checks without model credentials, including positive reference controls with the official engine's graders hidden during the solver's turn, and the planted-file and hostile-controller checks; none of it makes model calls. The separate `Model evaluation` workflow is started by hand only, uses the selected provider's API key secret and nothing else, and spends provider credit. Cross-repository model evaluation and private-result publication are future integration work.

## Results and baselines

See [`results/`](results/README.md) for aggregate benchmark records and reporting standards, including the upstream reference summary for [Aria Code Evals #14](results/aria-code-evals-14.md) (`google/gemini-3.5-flash`, `repeat=1`).

## License

The original files in this repository are [Apache License 2.0 licensed](LICENSE) (see [NOTICE](NOTICE) for the earlier MIT history). Aria Code is a separate dependency governed by its own license.
