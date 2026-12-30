"""Exercise real, local inference. No fixture responses or provider calls."""

from pathlib import Path
from time import perf_counter
import json

from playwright.sync_api import expect, sync_playwright

dest = Path("reports/demo")
dest.mkdir(parents=True, exist_ok=True)
times = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    page = b.new_page(viewport={"width": 1360, "height": 960})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto("http://127.0.0.1:8517/")
    body = page.locator("body")

    def click(text):
        """Choose the visible control with the requested label."""
        page.get_by_text(text, exact=True).first.click(timeout=5000)

    def check(text):
        """Wait for the expected screen and fail on an application exception."""
        expect(body).to_contain_text(text, timeout=60000)
        assert not page.locator('[data-testid="stException"]').count()

    def fresh():
        """Check that the previous verified reading has been cleared."""
        check("Rules preview")
        expect(page.locator(".verified")).to_have_count(0)

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(600)
        page.screenshot(path=dest / (name + ".png"))

    def run(name, expected="Signed term verified", lab=False):
        """Exercise a case and wait for its result before continuing."""
        start = perf_counter()
        click("Test with Qwen" if lab else "Verify signed term")
        check(expected)
        times.append(dict(test=name, visible_ms=round((perf_counter() - start) * 1000)))
        print(times[-1], flush=True)

    try:
        click("Review desk")
        fresh()
        run("ND-1 auto")
        check("1.248×")
        shot("live")
        click("Model trace · New extraction")
        check("input /")
        check("S1")
        shot("trace")
        click("Test limit (+48 bp)")
        check("Retained extraction")
        check("At minimum")
        click("Meranti Packaging")
        fresh()
        run("MP-1 auto")
        check("Escalate to analyst")
        click("Lake Bank · MP-2")
        fresh()
        run("MP-2 auto")
        check("S2 · DSCR >= 1.10×")
        with page.expect_download(timeout=6000) as dl:
            click("Download review note")
        note = dl.value.path().read_text()
        assert "Method: verified E5" in note and "MP-2" in note and "S2 >= 1.10x" in note
        click("Advanced settings")
        click("Check units and limits")
        fresh()
        run("MP-2 E6")
        click("Model trace · New extraction")
        check("Reading used / E6")
        click("Samudra Components")
        fresh()
        click("Standard reading")
        fresh()
        run("SC-1 E5")
        check("Request evidence")
        check("Withheld")
        click("Service checks")
        click("Simulate model outage")
        check("Simulated model outage")
        expect(page.get_by_role("button", name="Verify signed term")).to_be_disabled()
        click("Simulate model outage")
        fresh()
        click("Clause lab")
        for option, expected in [
            ("Percentage", "Verified limit"),
            ("Strict boundary", "Escalate to analyst"),
            ("Inclusive boundary", "Continue review"),
            ("Multiple limits", "Calculation withheld"),
        ]:
            if option != "Percentage":
                click(option)
                check("What to look for")
            run(option, expected, True)
            if option == "Percentage":
                shot("percentage")
            if option == "Multiple limits":
                shot("rejection")
        click("Review desk")
        fresh()
        check("Withheld")
        assert not errors, errors
        Path("reports/live-browser.json").write_text(json.dumps(times, indent=2))
    except Exception:
        print(body.inner_text()[:1700])
        page.screenshot(path=dest / "live-error.png")
        raise
    finally:
        b.close()
