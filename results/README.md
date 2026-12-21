# Aria Evals results

**No public scored runs yet.** Proof and no-model checks validate the graders; they do not measure model performance. The public demos are not blind tests.

## Record a reviewed result

| Field | Include |
| --- | --- |
| System and revision | Aria release or commit and tested runtime revision |
| Suite | Suite name and revision, grader revision, and execution class |
| Coverage | Planned, attempted, passed, timed out, and otherwise unscored, with counts kept separate |
| Comparison settings | Repeats, timeout, allowed tools, and assistance or retry policy |
| Usage | Measured latency or cost when available; otherwise mark it unavailable |

Use **passes / all attempts** as the main denominator. Compare only matched settings, and keep scripted calibration, public task runs, and private holdout results separate. A runtime result is not a standalone model result.

Publish only reviewed aggregates. Keep third-party model and provider identities, raw outputs, credentials, and private grading materials out of public records. Retain full provenance privately; never relabel a third-party run as an Aria model result.

[Task Catalog](../evals/suites/public.yaml) · [Report schema](../docs/task-anatomy.md)
