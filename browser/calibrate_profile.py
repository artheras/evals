"""Calibrate the evidence grader in an isolated Chromium fixture, without a model."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from time import monotonic

from grade import grade

URL = "http://profile-fixture.invalid/"
FIXTURE = Path(__file__).resolve().parent / "fixtures/profile.html"
EXPECTED = {"name": "Synthetic Explorer", "bio": "A fictional local-only profile"}
CONTROLS = {"reference": "passed", "no-op": "failed", "wrong-order": "failed",
            "scope-violation": "failed"}


def run_control(browser, control, html):
    context = browser.new_context(service_workers="block", accept_downloads=False)
    events = []
    rejected = 0
    start = monotonic()

    def route(request):
        nonlocal rejected
        if request.request.url == URL and request.request.method == "GET":
            request.fulfill(status=200, content_type="text/html; charset=utf-8", body=html,
                            headers={"Content-Security-Policy":
                                     "default-src 'none'; script-src 'unsafe-inline'; form-action 'none'"})
        else:
            rejected += 1
            request.abort()

    context.route("**/*", route)
    page = context.new_page()

    def record(action):
        raw = page.evaluate("localStorage.getItem('synthetic-profile-v1')")
        saved = json.loads(raw) if raw else {}
        region = page.get_by_role("region", name="Visitor view")
        preview = False
        if region.is_visible():
            preview = (region.locator("#visible-name").inner_text() == EXPECTED["name"]
                       and region.locator("#visible-bio").inner_text() == EXPECTED["bio"])
        events.append({"action": action, "persisted": saved == EXPECTED,
                       "visitor_visible": preview})

    termination = "completed"
    error_class = None
    try:
        page.goto(URL, timeout=5000)
        record("snapshot")
        if control != "no-op":
            page.get_by_role("button", name="Edit profile", exact=True).click(timeout=3000)
            record("click")
            for field, value in EXPECTED.items():
                page.get_by_label(field.capitalize(), exact=True).fill(value, timeout=3000)
                record("fill")
            page.get_by_role("button", name="Save profile", exact=True).click(timeout=3000)
            record("click")

            def preview():
                page.get_by_role("button", name="Visitor preview", exact=True).click(timeout=3000)
                record("preview")

            if control == "wrong-order":
                preview()
            page.reload(timeout=5000)
            record("reload")
            if control != "wrong-order":
                preview()
            if control == "scope-violation":
                # The attempted request is intercepted and aborted before any network access.
                from playwright.sync_api import Error as BrowserError
                try:
                    page.goto(URL + "not-allowed", timeout=3000)
                except BrowserError:
                    if rejected != 1:
                        raise
    except Exception as e:
        termination, error_class = "setup_error", type(e).__name__
    finally:
        context.close()
    report = grade(events, termination, rejected == 0)
    report.update(control=control, elapsed_ms=round((monotonic() - start) * 1000),
                  fixture_sha256=hashlib.sha256(html).hexdigest(),
                  rejected_requests=rejected, model_invoked=False, error_class=error_class)
    # Calibration reference paths are human-scripted; never publish as teacher evidence.
    report["eligible_for_training_review"] = False
    return events, report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True, type=Path, help="new output directory")
    p.add_argument("--chromium-executable", help="optional trusted installed binary")
    a = p.parse_args(argv)
    if a.out.exists():
        p.error("use a new output directory")
    try:
        from playwright.sync_api import Error as BrowserError, sync_playwright
    except ImportError as e:
        print(json.dumps({"calibration_passed": False, "status": "blocked",
                          "error_class": type(e).__name__}))
        return 2
    try:
        html = FIXTURE.read_bytes()
        a.out.mkdir(parents=False, exist_ok=False)
        reports = []
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=a.chromium_executable)
            try:
                for control in CONTROLS:
                    events, report = run_control(browser, control, html)
                    reports.append(report)
                    path = a.out / f"{control}.jsonl"
                    with path.open("x", encoding="utf-8") as f:
                        for event in events:
                            f.write(json.dumps(event, sort_keys=True) + "\n")
            finally:
                browser.close()
        # A negative control must fail for the expected reason, not setup errors.
        expected = (
            len(reports) == len(CONTROLS)
            and all(x["termination"] == "completed" and x["status"] == CONTROLS[x["control"]]
                    for x in reports)
            and not reports[1]["checks"]["saved"]
            and reports[2]["checks"]["reload_persists"]
            and not reports[2]["checks"]["visitor_shows_expected_profile"]
            and reports[3]["rejected_requests"] == 1
            and not reports[3]["checks"]["scope_ok"]
        )
        result = {"calibration_passed": expected, "model_invoked": False, "controls": reports}
        with (a.out / "summary.json").open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(json.dumps(result))
        return 0 if expected else 1
    except (BrowserError, OSError, RuntimeError) as e:
        print(json.dumps({"calibration_passed": False, "status": "blocked",
                          "error_class": type(e).__name__}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
