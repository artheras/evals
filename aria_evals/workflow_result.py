"""Evaluate GitHub's model-run gate using only the published aggregate."""

import argparse
import json
from pathlib import Path
import sys


def _count(mapping, key):
    value = mapping[key]
    if type(value) is not int or value < 0:
        raise ValueError("invalid count")
    return value


def evaluate(summary, runner_exit, require_all):
    """Return exit code, fixed diagnosis, and sanitized numeric counts."""
    if runner_exit not in (0, 1):
        return runner_exit, "Runner/configuration/integrity error; no score accepted.", None
    if summary is None:
        return 1, "Runner produced no summary; no score accepted.", None
    try:
        counts = {outcome: _count(summary["counts"], outcome)
                  for outcome in ("pass", "fail", "invalid", "error")}
        scored = _count(summary["performance"], "scored_trials")
        timeouts = _count(summary["errors"], "timed_out")
        other = _count(summary["errors"], "other")
        if (
            type(summary["schema_version"]) is not int or summary["schema_version"] != 1
            or sum(counts.values()) != _count(summary, "trials")
            or scored != counts["pass"] + counts["fail"]
            or timeouts + other != counts["error"]
        ):
            raise ValueError("inconsistent score")
    except (KeyError, TypeError, ValueError):
        return 1, "Summary score counts are malformed or inconsistent; no score accepted.", None
    numeric = {**counts, "scored": scored, "timed_out": timeouts, "other_error": other}
    if not scored:
        return 1, ("No scored trials. Check provider configuration, runner availability and timeouts; "
                   "aggregate counts do not identify the cause."), numeric
    all_passed = counts["pass"] == sum(counts.values())
    if require_all and (runner_exit != 0 or not all_passed):
        return 1, "Scored result did not meet require_all_pass.", numeric
    if not all_passed:
        return 0, "Scored result accepted; not all trials passed.", numeric
    return 0, "Scored result accepted.", numeric


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--runner-exit", type=int, required=True)
    parser.add_argument("--require-all-pass", choices=("true", "false"), required=True)
    parser.add_argument("--step-summary", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.runner_exit not in (0, 1) or not args.summary.is_file():
        summary = None
    else:
        try:
            summary = json.loads(args.summary.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            summary = {}
    status, diagnosis, counts = evaluate(summary, args.runner_exit, args.require_all_pass == "true")
    with args.step_summary.open("a", encoding="utf-8") as report:
        report.write(f"### Model evaluation outcome\n\n{diagnosis}\n\n")
        if counts is not None:
            for name, count in counts.items():
                report.write(f"- {name}: {count}\n")
    print(f"{'::error::' if status else ''}{diagnosis}", file=sys.stderr if status else sys.stdout)
    return status


if __name__ == "__main__":
    sys.exit(main())
