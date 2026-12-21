# Context handling demos

Five independent synthetic examples illustrate how Aria Evals can score corrections, negation, withdrawal, and asking only about missing information. The public 30-task catalog is unchanged. These examples are **not a holdout, training dataset, or model score**.

## Run locally

From the repository root, with Python 3.10+ and no dependencies:

```sh
python demos/context-handling/grade.py --self-test
python demos/context-handling/grade.py /path/to/predictions.json
```

For each attempt, pass only the case's `context` (if present) and `prompt` to your model. Ask for a single JSON object with `decision` (one of `hold`, `withdraw`, `preview`, or `ask`), `changes` (only the fields that were requested or are already established), and `ask` (the missing field name or null). Do not pass the fixture's `expected` field to the model. Save predictions as a JSON object keyed by case ID, with the model's parsed object as each value. Nothing is sent or executed by the grader.

A case passes only if all fields match, including the absence of extra changes and the exact missing-field name. Missing or malformed predictions count as failures. Unknown case IDs and duplicate JSON keys are rejected. A passing self-test validates the grader, not a model.
