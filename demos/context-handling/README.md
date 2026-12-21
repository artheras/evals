# Context Handling Demos

Five original synthetic examples illustrate correction, negation, withdrawal, and asking only about missing information. They are separate from the 30-task catalog and are not a holdout, training dataset, or model score.

## Run locally

From the repository root, with Python 3.10+ and no dependencies:

```sh
python demos/context-handling/grade.py --self-test
```

This checks the grader against reference answers and negative controls. It does not call a model or execute any proposed change.

## Score predictions

Save this example as `predictions.json`:

```json
{
  "garden-correct": {
    "decision": "preview",
    "changes": {"opening_time": "09:00"},
    "ask": null
  }
}
```

```sh
python demos/context-handling/grade.py predictions.json
```

This hand-written example passes one of five cases; the four missing predictions fail. It is not a model result.

For an actual model run, give the model only each case's `prompt` and optional `context` from [cases.json](cases.json). Do not pass `expected`. Request a JSON object with `decision` (`hold`, `withdraw`, `preview`, or `ask`), `changes` (only requested or established values), and `ask` (one missing field name or null). Save the parsed responses under their case IDs. All three fields must match with no extras. The grader rejects unknown IDs and duplicate JSON keys.
