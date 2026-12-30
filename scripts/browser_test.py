"""End-to-end checks against a running local Streamlit instance and API."""

import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

dest = Path(os.environ.get("CAPTURES", "reports/demo"))
dest.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    page = b.new_page(viewport={"width": 1360, "height": 960})
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto("http://127.0.0.1:8517/")

    def check(text):
        """Wait for the expected screen and fail on an application exception."""
        expect(page.locator("body")).to_contain_text(text, timeout=10000)
        assert not page.locator('[data-testid="stException"]').count()

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(550)
        if name not in ("evaluation", "research"):
            check("Download review note")
        page.screenshot(path=dest / (name + ".png"))

    def click(text):
        """Choose the visible control with the requested label."""
        page.get_by_text(text, exact=True).first.click(timeout=4000)

    try:
        click("Review desk")
        check("1.248×")
        shot("review")
        click("Test limit (+48 bp)")
        check("At minimum")
        shot("boundary")
        click("Reset to 0")
        check("Within limit")
        shot("base")
        click("+50 bp")
        check("Projected shortfall")
        click("Meranti Packaging")
        check("Escalate to analyst")
        check("-0.050×")
        shot("delta")
        click("Lake Bank · MP-2")
        check("+0.100×")
        check("Continue review")
        shot("lake")
        click("Calculation trail and source details")
        check("1200 / 1000")
        with page.expect_download(timeout=5000) as capture:
            click("Download review note")
        text = capture.value.path().read_text()
        assert "MP-2" in text and "1.200" in text and "1.10" in text
        click("Samudra Components")
        check("Request evidence")
        check("Withheld")
        shot("missing")
        click("Service checks")
        click("Simulate model outage")
        check("Simulated model outage")
        shot("drill")
        click("Simulate model outage")
        expect(page.locator("body")).not_to_contain_text("Simulated model outage")
        click("Portfolio research")
        check("Why trading facilities?")
        shot("research")
        click("AI evaluation")
        check("Critical rejections")
        check("30 new synthetic reviews")
        shot("evaluation")
        click("Prompt optimization · Development only")
        check("Exact triples")
        check("E5")
        click("Review desk")
        click("Nusantara Distribution")
        check("1.300×")
        import json
        from time import perf_counter

        durations = []
        for i in range(30):
            start = perf_counter()
            click("Test limit (+48 bp)" if i % 2 == 0 else "+50 bp")
            expect(page.locator(".scenario strong")).to_have_text(
                "At minimum" if i % 2 == 0 else "Projected shortfall"
            )
            durations.append(round((perf_counter() - start) * 1000, 2))
        (dest.parent / "browser-v12.json").write_text(
            json.dumps(
                dict(
                    actions=30,
                    trigger="rate switch to visible status",
                    p50_ms=sorted(durations)[14],
                    p95_ms=sorted(durations)[28],
                    ms=durations,
                ),
                indent=2,
            )
        )
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(450)
        page.screenshot(path=dest / "mobile.png", full_page=True)
        assert page.locator("body").evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        click("Meranti Packaging")
        page.get_by_text("Delta Bank · MP-1", exact=True).first.click()
        check("Escalate to analyst")
        page.get_by_text("Lake Bank · MP-2", exact=True).first.click()
        check("+0.100×")
        page.locator(".metrics").scroll_into_view_if_needed()
        page.screenshot(path=dest / "mobile-review.png")
        assert not errors, errors
        print(
            "PASS · rate boundary, lender switch, download, hold, outage, recovery, research, mobile"
        )
    except Exception:
        print(page.locator("body").inner_text()[:1000])
        page.screenshot(path=dest / "error.png")
        raise
    finally:
        b.close()
