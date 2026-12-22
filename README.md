# Aria Evals

[![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-64748b?style=flat-square)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3776ab?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Aria Code](https://img.shields.io/badge/engine-aria--code-111827?style=flat-square)](https://github.com/artheras/aria-code)

**Did the system actually finish the task?**

Aria Evals contains reproducible public checks for task completion, context handling, browser evidence, and model checkpoint calibration. Each entry below measures something different.

| Start here | What it checks | How to start |
| --- | --- | --- |
| [Task Catalog](evals/suites/public.yaml) | 30 synthetic tasks with executable graders and reference controls | [Run the catalog locally](#run-the-task-catalog-locally) |
| [Context Handling Demos](demos/context-handling/README.md) | 5 independent examples of correction, negation, withdrawal, and clarification | Run the offline Python grader; no dependencies or model calls |
| [Browser Evidence Grader](browser/README.md) | Whether a recorded browser action was saved and independently verified after reload | Score a recorded fixture or run the scripted calibration |
| [Colab Checkpoint Evaluator](scripts/eval_colab_checkpoint.py) | 8 synthetic checks for tool-call JSON, screen bbox targeting, safety refusal, and missing-data honesty | [Evaluate a Colab checkpoint](#evaluate-a-colab-or-custom-checkpoint) |

The demos and browser grader are **not part of the 30-task catalog**. Public examples and calibration are not evidence of performance on unseen tasks. A task-run result describes the tested system and configuration, not the underlying model in isolation.

## Task Catalog

| Task group | Count | What the grader checks |
| --- | ---: | --- |
| Core examples | 3 | Text matches the required output |
| Coding, finance, and logistics | 12 | Text or CSV matches the expected result |
| Firmware | 5 | C source compiles and passes the test harness |
| Control | 5 | A simulated controller meets stability, limits, and target requirements |
| 3D geometry | 5 | An OBJ mesh meets dimensional and geometry checks |

During an agent attempt, the harness withholds the grader. Reference solutions and known-wrong answers are used to check the grading system.

**Browser example:** Opening a page and saying “saved” is not a pass. An independent observer must verify the intended change after reload and in a fresh visitor view.

## Read the results

See [results and reporting policy](results/README.md) and the [report schema](docs/task-anatomy.md). Start with **passes / all attempts**, alongside timeouts and other unscored attempts. Compare only matching catalog revisions, runtimes, and settings. Eight catalog tasks overlap with the engine's own suites; compatible summaries also report the result without that overlap.

Private holdout tasks, raw traces, and customer data are not published here.

## Run the task catalog locally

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

## Evaluate a Colab or Custom Checkpoint

Use the stdlib-only evaluator [`scripts/eval_colab_checkpoint.py`](scripts/eval_colab_checkpoint.py) to smoke-check any Google Colab checkpoint or OpenAI-compatible endpoint (vLLM, Cloud Run, Ollama):

```bash
# Public synthetic smoke suite
python scripts/eval_colab_checkpoint.py \
  --endpoint http://localhost:8000 \
  --model aria \
  --out results/ckpt-eval.json \
  --min-rate 0.85

# Run against your PRIVATE holdout suite (kept outside this repo)
python scripts/eval_colab_checkpoint.py \
  --cases /path/to/private/holdout_cases.jsonl \
  --endpoint http://localhost:8000 \
  --model aria \
  --out /path/to/private/results/ckpt-eval.json
```

Offline JSONL scoring (`--predictions preds.jsonl` with `{"id": "...", "response": "..."}`) is also supported.

## Public vs. Private Boundary

| Belongs in this **Public** repo | Must stay in a **Private** repo / bucket |
| --- | --- |
| Generic grading harnesses, CLIs, and isolation rules | Private holdout eval suites & real business cases |
| Synthetic calibration cases (30-task catalog, 8-case Colab smoke suite) | Real user prompts, screenshots, Leap recordings, failure traces |
| Reviewed aggregate metrics (no raw outputs or secrets) | Model weights, LoRA adapters, training corpora, Colab notebooks |
| Public methodology, schemas, and docs | API keys, `.env` files, tenant data, customer exports |

## Contribute

[Contribution guide](CONTRIBUTING.md) · [Repository responsibilities](docs/collaboration.md) · [Apache 2.0](LICENSE) · [Notices](NOTICE)
