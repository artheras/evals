# Aria Evals

> **Did the system actually finish the task?**

Aria Evals is a public, reproducible evaluation harness for checking task completion, context handling, browser evidence, and model checkpoint calibration. Each component below measures something different and can be run independently.

## Components

1. **[Task Catalog](evals/suites/public.yaml)** — 30 synthetic tasks across coding, finance, logistics, firmware, control, and 3D geometry, paired with executable graders and reference controls.
2. **[Context Handling Demos](demos/context-handling/README.md)** — 5 standalone offline examples testing correction, negation, withdrawal, and clarification with no external dependencies or model calls.
3. **[Browser Evidence Grader](browser/README.md)** — Verifies whether a recorded browser action actually persisted after reload and in a fresh visitor view, rather than trusting an agent's claim that it saved.
4. **[Colab Checkpoint Evaluator](scripts/eval_colab_checkpoint.py)** — 8 stdlib-only synthetic checks for tool-call JSON, screen bounding-box targeting, safety refusal, and missing-data honesty against any OpenAI-compatible endpoint or offline JSONL predictions.

> [!IMPORTANT]
> The context-handling demos and browser grader are **not part of the 30-task catalog**. Public examples and calibration checks are not evidence of performance on unseen tasks. Every run describes the tested system and configuration, not the underlying model in isolation.

## Task Catalog

| Task group | Tasks | What the grader checks |
| --- | ---: | --- |
| Core examples | 3 | Exact match against required text output |
| Coding, finance, and logistics | 12 | Text or CSV output matches expected result |
| Firmware | 5 | C source compiles and passes the test harness |
| Control | 5 | Simulated controller meets stability, limits, and targets |
| 3D geometry | 5 | OBJ mesh passes dimensional and geometry checks |
| **Total** | **30** | Executable verification with withheld graders[^1] |

## Verification & Reporting

- **Start with `passes / all attempts`**, reported alongside timeouts and other unscored attempts. Missing usage or cost is recorded as unknown, not zero.
- **Compare like with like.** Only compare runs with matching catalog revisions, runtimes, and timeout/repeat settings. Eight catalog tasks overlap with the engine's own suites; compatible summaries also report the non-overlapping subset[^2].
- **Independent browser observation.** Opening a page and reporting "saved" is not a pass; an independent observer must confirm the intended state after reload and in a fresh visitor view.
- **Schemas and policy.** See [results and reporting policy](results/README.md) and [task anatomy & report schema](docs/task-anatomy.md).

## Quickstart

Requires Python 3.12 or 3.13 on a POSIX system (and a C compiler for firmware checks). No model API key is required to validate the harness and run the local test suite:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
aria-evals doctor
aria-evals validate
python -m pytest -q tests
```

<details>
<summary>Preflight with the pinned engine (or Docker)</summary>

```bash
python -m pip install -e '.[dev,runner]'
aria-evals check --output runs/preflight
```

This executes a no-op solver whose empty answers must fail for the preflight to pass. The engine commit is pinned in [`registry.json`](registry.json). With Docker: `docker build -t aria-evals .` and `docker run --rm aria-evals` (pass `--build-arg INSTALL_RUNNER=1` to include the engine).

</details>

<details>
<summary>Run a model and diff against a baseline</summary>

Configure provider credentials locally through Aria Code. Model-backed runs make live provider calls and may incur charges; use a new output directory per run.

```bash
aria-evals run \
  --model YOUR_MODEL \
  --provider YOUR_PROVIDER \
  --repeat 3 \
  --solve-timeout 900 \
  --output runs/candidate

aria-evals diff runs/baseline runs/candidate
```

Public GitHub CI runs **Proof** checks only. Share reviewed aggregate metrics rather than raw model outputs.

</details>

<details>
<summary>Evaluate a Colab or custom OpenAI-compatible checkpoint</summary>

Run [`scripts/eval_colab_checkpoint.py`](scripts/eval_colab_checkpoint.py) against any vLLM, Cloud Run, Ollama, or Colab endpoint, or score offline JSONL predictions (`--predictions preds.jsonl` with `{"id": "...", "response": "..."}`):

```bash
# Public synthetic smoke suite
python scripts/eval_colab_checkpoint.py \
  --endpoint http://localhost:8000 \
  --model aria \
  --out results/ckpt-eval.json \
  --min-rate 0.85

# Private holdout suite (kept outside this repository)
python scripts/eval_colab_checkpoint.py \
  --cases /path/to/private/holdout_cases.jsonl \
  --endpoint http://localhost:8000 \
  --model aria \
  --out /path/to/private/results/ckpt-eval.json
```

</details>

## Public vs. Private Boundary

Private holdout tasks, raw traces, and customer data are never published in this repository.

| Public repository | Private repository / storage |
| --- | --- |
| Generic grading harnesses, CLIs, and isolation rules | Private holdout suites and real business cases |
| Synthetic calibration cases (30-task catalog, 8-case smoke suite) | Real user prompts, screenshots, session recordings, failure traces |
| Reviewed aggregate metrics (no raw outputs or secrets) | Model weights, LoRA adapters, training corpora, Colab notebooks |
| Public methodology, schemas, and documentation | API keys, `.env` files, tenant data, customer exports |

## Contribute

[Contribution guide](CONTRIBUTING.md) · [Repository responsibilities](docs/collaboration.md) · [Apache 2.0](LICENSE) · [Notices](NOTICE)

[^1]: During an agent attempt, the harness withholds the grader. Reference solutions and known-wrong answers are used to verify the grading system itself.
[^2]: Eight of the 30 catalog tasks overlap with Aria Code's own test suites. Compatible summary reports include both the full 30-task score and the 22-task non-overlapping score.
