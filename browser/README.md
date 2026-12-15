# Browser evidence eval (offline)

Score a synthetic browser task after a run. The test harness, not the model,
must supply the process termination, an independent check of navigation/write
scope, and JSONL events from a fresh browser. The CLI does not connect to sites,
start a model, or inspect private browser profiles.

```sh
python browser/grade.py --evidence observer.jsonl --termination completed --scope clean
```

Each record contains an actual browser action, plus independent boolean
`persisted` (expected synthetic fields match stored state) and
`visitor_visible` (both expected values visible in visitor view). Start in a clean
context. Success requires observation, a mutation with saved state, a later
reload with persisted values, then visual verification in visitor view. An
exit of 0 from the agent is not evidence. Timeout/incomplete attempts fail,
and missing/invalid evidence or provider/setup failures are blocked. An attempted
or executed out-of-scope action recorded by the harness fails the scope gate.

This grader is a first adapter for controlled browser tasks, not yet a
cross-site runner or proof of a production backend write. A pass means review
for training eligibility, not automatic export. Collect matched model/version,
runtime/commit, elapsed time and assistance in the scorecard. Keep the public
synthetic fixture code and grader open; never publish private holdout prompts,
customer data, credentials or raw hosted-provider logs. Verify model and
provider data terms before redistributing any teacher outputs.

## Calibrate with an isolated Chromium fixture

```sh
python -m pip install playwright==1.62.0
python -m playwright install --only-shell chromium
python browser/calibrate_profile.py --out runs/browser-calibration
```

This launches a real headless browser with a disposable profile. All requests
are intercepted; only the bundled fictional page can be loaded. The positive
control saves, reloads, and renders the visitor preview. Negative controls do
nothing, preview before reload, or attempt to leave the approved route. Each
negative control must fail for its own reason; browser setup errors cannot turn
a negative control green. The output directory must be new.

The driver is scripted to test the grader. It does not invoke or compare AI
models, and its trajectories are not teacher samples. A model-run harness must
keep scoring and expected outcomes outside the model-visible workspace and
pass independent evidence into the same grader.

## Run Aria Code against the fixture without help

Use a trusted Aria Code build that implements `browser_only`; the driver does
not bypass approvals. Start an Ollama server on literal loopback using a model
already available locally. There is no remote-provider option in this driver.

```sh
python -m pip install playwright==1.62.0 mcp
python browser/model_profile.py --aria /absolute/path/to/aria-code \
  --model YOUR_LOCAL_MODEL --case-id profile-a --out runs/aria-profile-a
```

Run matching case IDs to compare models. The subprocess gets a fresh HOME and
workspace, browser-only MCP controls, no provider credentials and no grader API.
It cannot navigate to other services through the fixture. The trusted local
executables and host isolation are still prerequisites; this is not a sandbox
for an arbitrary external binary. Tool calls and stderr stay in the private
output directory; retain the summary, not raw transcripts, when sharing results.
The grader checks actual saves and reloads, and refuses to count out-of-scope
tool attempts. A timeout or empty run does not pass even if the CLI exits 0.
