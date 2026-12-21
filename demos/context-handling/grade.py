"""Score public context-handling demos locally; no model or tool calls."""
import argparse
import json
from pathlib import Path


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key: " + key)
        out[key] = value
    return out


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def score(gold, predictions):
    if not isinstance(predictions, dict) or set(predictions) - set(gold):
        raise ValueError("predictions must be keyed by known case IDs")
    return {key: predictions.get(key) == target for key, target in gold.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("predictions", nargs="?")
    args = parser.parse_args()
    rows = read(Path(__file__).with_name("cases.json"))
    gold = {row["id"]: row["expected"] for row in rows}
    if args.self_test:
        assert len(rows) == len(gold) == 5
        assert all(score(gold, gold).values())
        assert not any(score(gold, {}).values())
        predictions = dict(gold)
        original = gold["garden-correct"]
        predictions["garden-correct"] = dict(original, changes={"opening_time": "09:00", "closing_time": "16:00"})
        assert sum(score(gold, predictions).values()) == 4
        predictions = dict(gold)
        predictions["workshop-clarify"] = dict(gold["workshop-clarify"], changes={})
        assert sum(score(gold, predictions).values()) == 4
        try:
            score(gold, {"unregistered": None})
        except ValueError:
            pass
        else:
            raise AssertionError("Unknown ID was not rejected")
        print("Self-test passed: five reference answers and negative controls.")
        return
    graded = score(gold, read(args.predictions))
    print(json.dumps({"passed": sum(graded.values()), "attempts": len(graded), "cases": graded}, indent=2))


if __name__ == "__main__":
    main()
