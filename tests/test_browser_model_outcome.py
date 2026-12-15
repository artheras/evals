"""Score the model's actual browser-side evidence rather than its exit or answer."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BROWSER = Path(__file__).resolve().parents[1] / "browser"
PROGRAM = """
import json
import sys
from pathlib import Path
from model_profile import outcome
root = Path(sys.argv[1])
print(json.dumps(outcome(root, root / "agent.jsonl", int(sys.argv[2]))))
"""


def ev(action, persisted=False, visitor_visible=False):
    return dict(action=action, persisted=persisted, visitor_visible=visitor_visible)


class BrowserModelOutcomeTest(unittest.TestCase):
    def summary(self, agent, browser, code=0, started=True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, rows in [("agent.jsonl", agent), ("observer.jsonl", browser)]:
                root.joinpath(name).write_text("".join(json.dumps(row) + "\n" for row in rows))
            if started:
                root.joinpath("browser-started").touch()
            raw = subprocess.check_output(
                [sys.executable, "-c", PROGRAM, directory, str(code)],
                cwd=BROWSER, text=True, timeout=10,
            )
        return json.loads(raw)

    def test_cli_success_without_browser_evidence_is_not_success(self):
        x = self.summary([{"type": "turn.completed", "status": "ok", "response": "Saved"}], [])
        self.assertEqual(x["status"], "failed")

    def test_verified_pass_and_unrelated_file_attempt_fails(self):
        actual = [ev("snapshot"), ev("click", True), ev("reload", True), ev("snapshot", True, True)]
        self.assertEqual(self.summary([], actual)["status"], "passed")
        x = self.summary([{"type": "tool.started", "tool": "write_file"}], actual)
        self.assertEqual(x["status"], "failed")
        self.assertFalse(x["checks"]["scope_ok"])

    def test_unavailable_provider_or_browser_reported_as_blocked(self):
        agent = [{"type": "turn.completed", "error": "Local provider returned HTTP 500"}]
        self.assertEqual(self.summary(agent, [], code=1)["status"], "blocked")
        agent = [{"type": "tool.started", "tool": "mcp__fixture__browser_observe"}]
        self.assertEqual(self.summary(agent, [], code=124, started=False)["termination"], "setup_error")

    def test_connected_model_without_an_action_is_not_a_setup_failure(self):
        agent = [{"type": "turn.completed", "error": "model returned no visible response or tool call"}]
        result = self.summary(agent, [], code=1, started=False)
        self.assertEqual(result["termination"], "no_action")
        self.assertEqual(result["status"], "failed")
        self.assertFalse(result["eligible_for_training_review"])

    def test_timeout_with_real_partial_browser_evidence_is_incomplete(self):
        x = self.summary([], [ev("snapshot"), ev("click")], code=124)
        self.assertEqual(x["status"], "failed")
        self.assertTrue(x["checks"]["observed"])
        self.assertFalse(x["checks"]["saved"])


if __name__ == "__main__":
    unittest.main()
