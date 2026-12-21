# Aria Evals

**Did Aria Code actually finish the task?**

A public catalog of 30 synthetic tasks with executable graders, reference solutions, and known-wrong answers for calibration. Each grader is withheld during the agent's attempt. The catalog is public, so its scores do not measure performance on unseen tasks.

[Browse tasks](evals/suites/public.yaml) · [View results policy](results/README.md) · [Run locally](#run-locally)

## What counts as done

**Browser example:** Create a world → save → reload → confirm it appears in the visitor view. A reply that says “saved” is not evidence. The grader needs an independent observer to confirm that the expected state persisted and is visible to a visitor.

The [browser evidence grader](browser/README.md) is a separate offline tool. It reads recorded evidence, does not launch a browser or model, and is not one of the 30 catalog tasks.

| Task group | Count | What the grader checks |
| --- | ---: | --- |
| Core examples | 3 | Text matches the required output |
| Coding, finance, and logistics | 12 | Text or CSV matches the expected result |
| Firmware | 5 | C source compiles and passes the test harness |
| Control | 5 | A simulated controller meets stability, limits, and target requirements |
| 3D geometry | 5 | An OBJ mesh meets dimensional and geometry checks |

## Read the results

Start with **passed / all attempts**, next to the timeout and other unscored counts. A pass rate calculated from scored attempts only is not the overall completion rate. Reference-solution tests and no-model preflights verify the grader; they are not model results.

Only compare runs with matching catalog, engine, and run settings. Eight tasks overlap with the engine's own suites; summaries also report results without that overlap. Public task results and upstream reference runs describe different suites. See [archived results](results/README.md) and the [report schema](docs/task-anatomy.md).

Private holdout tasks, raw traces, and customer data are not published here.

[Context handling demos](demos/context-handling/README.md) provide a separate five-case offline grader for corrections, negation, withdrawal, and clarification.

## Run locally

Use Python 3.12 or 3.13 on a POSIX system. Install a C compiler for firmware checks. No model key is needed for these checks.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
aria-evals doctor
aria-evals validate
python -m pytest -q tests
```

<details>
<summary>Preflight with the pinned engine</summary>

```bash
python -m pip install -e '.[dev,runner]'
aria-evals check --output runs/preflight
```

This runs a no-op solver. Its empty answers must fail for the preflight to pass. The engine commit is pinned in [registry.json](registry.json). For Docker, run `docker build -t aria-evals .` and `docker run --rm aria-evals`; use the build argument `INSTALL_RUNNER=1` to include the engine.

</details>

<details>
<summary>Run a model and keep a comparable record</summary>

Configure credentials locally through Aria Code. The following command makes provider calls and may incur charges. Use a new output directory for each run.

```bash
aria-evals run \
  --model YOUR_MODEL \
  --provider YOUR_PROVIDER \
  --repeat 3 \
  --solve-timeout 900 \
  --output runs/candidate
aria-evals diff runs/baseline runs/candidate
```

Public GitHub CI runs **Proof** only. Model-backed runs are explicit local/private operations and may incur provider charges. Share reviewed aggregates, not raw model output. Missing usage or cost is unknown, not zero. See [task layout and report fields](docs/task-anatomy.md) for details.

</details>

## Contribute

[Contribution guide](CONTRIBUTING.md) · [Repository responsibilities](docs/collaboration.md) · [Apache 2.0](LICENSE) · [Notices](NOTICE)
