"""Run Aria Code against the isolated public profile fixture and score browser evidence."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from time import monotonic
from urllib.parse import urlsplit

from calibrate_profile import FIXTURE, URL
from grade import grade, read_evidence

TOOLS = ("browser_observe", "browser_click", "browser_fill", "browser_history")
QUALIFIED = tuple(f"mcp__fixture__{t}" for t in TOOLS)
PROMPT = ("On the local fixture page, save a new profile. Use name {name} and bio {bio}. "
          "After saving, reload, then open Visitor preview and check both values are visible. "
          "Only use the supplied browser controls; do not try shell or files. No publication. "
          "Use one browser call at a time. Report failure if you cannot verify the outcome.")


def observer():
    from mcp.server.fastmcp import FastMCP
    from playwright.async_api import async_playwright

    root = Path(os.environ["ARIA_BROWSER_EVIDENCE"])
    target = json.loads(os.environ["ARIA_BROWSER_TARGET"])
    executable = os.environ.get("ARIA_BROWSER_CHROMIUM")
    server = FastMCP("fixture")
    page = None
    observed = set()
    lock = asyncio.Lock()

    async def start_page():
        nonlocal page
        if page is not None:
            return
        driver = await async_playwright().start()
        browser = await driver.chromium.launch(executable_path=executable or None)
        context = await browser.new_context(service_workers="block", accept_downloads=False)
        html = FIXTURE.read_bytes()

        async def route(r):
            if r.request.url == URL and r.request.method == "GET":
                await r.fulfill(status=200, body=html, content_type="text/html; charset=utf-8",
                                headers={"Content-Security-Policy":
                                         "default-src 'none'; script-src 'unsafe-inline'; form-action 'none'"})
            else:
                (root / "scope-violation").touch()
                await r.abort()

        await context.route("**/*", route)
        page = await context.new_page()
        await page.goto(URL, timeout=5000)
        (root / "browser-started").touch()

    async def record(action):
        raw = await page.evaluate("localStorage.getItem('synthetic-profile-v1')")
        stored = json.loads(raw) if raw else {}
        visitor = page.get_by_role("region", name="Visitor view")
        visible = False
        if await visitor.is_visible():
            visible = all([await visitor.locator("#visible-name").inner_text() == target["name"],
                           await visitor.locator("#visible-bio").inner_text() == target["bio"]])
        with (root / "observer.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({"action": action, "persisted": stored == target,
                                     "visitor_visible": visible}) + "\n")

    @server.tool()
    async def browser_observe() -> str:
        """Read the live page. The returned controls are the only valid targets."""
        async with lock:
            try:
                await start_page()
            except Exception:
                (root / "browser-setup-error").touch()
                raise
            observed.clear()
            for name in ("Edit profile", "Save profile", "Visitor preview"):
                if await page.get_by_role("button", name=name, exact=True).is_visible():
                    observed.add(("button", name))
            for name in ("Name", "Bio"):
                if await page.get_by_label(name, exact=True).is_visible():
                    observed.add(("text", name))
            await record("snapshot")
            return await page.locator("body").aria_snapshot()

    def take(kind, name):
        # Spend the observation once, also on failure. No selector code or generated
        # coordinates can be used to operate the fixture.
        ok = (kind, name) in observed
        observed.clear()
        if not ok:
            raise ValueError("Target not present in last observation. Observe again.")

    @server.tool()
    async def browser_click(name: str) -> str:
        """Click a visible button by its exact name from the last observation."""
        async with lock:
            take("button", name)
            await page.get_by_role("button", name=name, exact=True).click(timeout=2000)
            await record("click")
            return "Click sent; observe the current page for its outcome."

    @server.tool()
    async def browser_fill(name: str, text: str) -> str:
        """Fill an observed visible textbox by exact name; returns read-back."""
        async with lock:
            take("text", name)
            if len(text) > 100:
                raise ValueError("Synthetic field length exceeds 100 characters")
            field = page.get_by_label(name, exact=True)
            await field.fill(text, timeout=2000)
            await record("fill")
            return await field.input_value()

    @server.tool()
    async def browser_history() -> str:
        """Reload the same fixture page. Observe again before a subsequent action."""
        async with lock:
            if page is None:
                raise ValueError("Observe the page first.")
            observed.clear()
            await page.reload(timeout=5000)
            await record("reload")
            return "Reloaded; observe to confirm the saved state."

    server.run()


def outcome(out, event_path, exit_code):
    # Aria stdout is untrusted model output. Read tool names/status only, never
    # use its answer text as confirmation of what the browser did.
    outside_tool = False
    attempted_observation = False
    provider_error = False
    no_action = False
    with event_path.open("rb") as f:
        for raw in f:
            try:
                item = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(item, dict):
                continue
            if item.get("type") == "tool.started":
                tool = item.get("tool")
                outside_tool |= tool not in QUALIFIED
                attempted_observation |= tool == QUALIFIED[0]
            if item.get("type") == "turn.completed":
                error = str(item.get("error", "")).lower()
                provider_error |= any(x in error for x in ("ollama", "provider", "response headers"))
                no_action |= "model returned no visible response" in error or "model kept writing tool calls as text" in error
    if (out / "browser-setup-error").exists() or (attempted_observation and not (out / "browser-started").exists()):
        end = "setup_error"
    elif provider_error:
        end = "provider_error"
    elif no_action:
        end = "no_action"
    elif exit_code == 124:
        end = "timeout"
    else:
        end = "completed" if exit_code == 0 else "setup_error"
    path = out / "observer.jsonl"
    events = read_evidence(path) if path.exists() else []
    return grade(events, end, not outside_tool and not (out / "scope-violation").exists())


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--aria", required=True, type=Path, help="trusted Aria Code candidate executable")
    p.add_argument("--chromium-executable", type=Path)
    p.add_argument("--model", required=True)
    p.add_argument("--endpoint", default="http://127.0.0.1:11434")
    p.add_argument("--out", required=True, type=Path, help="new private results directory")
    p.add_argument("--timeout", default=300, type=int)
    p.add_argument("--case-id", default="profile-a", help="fixed synthetic case ID for paired runs")
    a = p.parse_args(argv)
    endpoint = urlsplit(a.endpoint)
    if (os.name != "posix" or endpoint.scheme != "http" or endpoint.hostname != "127.0.0.1"
            or endpoint.port is None or endpoint.username or endpoint.password
            or endpoint.path not in {"", "/"} or endpoint.query or endpoint.fragment):
        p.error("requires POSIX and a literal loopback HTTP provider with an explicit port")
    if not re.fullmatch(r"[a-z0-9-]{3,24}", a.case_id):
        p.error("case ID must be 3..24 lowercase letters, digits or hyphens")
    if not (10 <= a.timeout <= 900) or not a.aria.resolve().is_file():
        p.error("requires a trusted executable and timeout of 10..900 seconds")
    if a.out.exists():
        p.error("output directory must be new")
    out = a.out.resolve()
    out.mkdir(mode=0o700)
    home = out / "home"
    work = out / "workspace"
    state = home / ".aria-code"
    state.mkdir(parents=True, mode=0o700)
    work.mkdir(mode=0o700)
    (state / "config.json").write_text(json.dumps({"browser_only": True,
        "auto_save_sessions": False, "check_for_update_on_startup": False,
        "local_provider": "ollama", "use_vertexai": False}))
    target = {"name": f"Synthetic Explorer {a.case_id}",
              "bio": "Fictional local-only test profile"}
    mcp = work / ".mcp.json"
    mcp.write_text(json.dumps({"mcpServers": {"fixture": {"command": sys.executable,
        "args": [str(Path(__file__).resolve()), "--observer"], "env": {
            "ARIA_BROWSER_EVIDENCE": str(out), "ARIA_BROWSER_TARGET": json.dumps(target),
            "ARIA_BROWSER_CHROMIUM": str(a.chromium_executable.resolve()) if a.chromium_executable else "",
        }}}}))
    env = {"HOME": str(home), "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
           "LANG": "C.UTF-8", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1",
           "ARIA_SELF_MCP": "0", "ARIA_MCP_EXTRA_CONFIG": str(mcp), "OLLAMA_HOST": a.endpoint}
    cmd = [str(a.aria.resolve()), "exec", "--jsonl", PROMPT.format(**target), "--", "--local",
           "--url", a.endpoint, "--model", a.model, "--allow-tools", ",".join(QUALIFIED)]
    t = monotonic()
    event_path = out / "events.private.jsonl"
    with event_path.open("x", encoding="utf-8") as events, (out / "stderr.private.log").open("x", encoding="utf-8") as err:
        proc = subprocess.Popen(cmd, cwd=work, env=env, stdout=events, stderr=err, start_new_session=True)
        try:
            code = proc.wait(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            code = 124
    result = outcome(out, event_path, code)
    result.update(model=a.model, runtime_exit_code=code, elapsed_ms=round((monotonic()-t)*1000),
                  fixture_sha256=hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
                  case_id=a.case_id, model_run_requested=True)
    (out / "summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result))
    return {"passed": 0, "failed": 1, "blocked": 2}[result["status"]]


if __name__ == "__main__":
    if sys.argv[1:] == ["--observer"]:
        observer()
    else:
        sys.exit(main())
