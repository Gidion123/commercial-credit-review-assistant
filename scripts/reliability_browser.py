"""Exercise public filings, scenario controls and maturity evidence in Chrome."""

import json
from pathlib import Path
from time import perf_counter
from playwright.sync_api import sync_playwright, expect

dest = Path(".local-pdfs/screens")
dest.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport=dict(width=1400, height=1024))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8517")
    body = page.locator("body")
    timings = []

    def check(s):
        """Wait for the expected screen and fail on an application exception."""
        expect(body).to_contain_text(s, timeout=17000)
        assert not page.locator('[data-testid="stException"]').count()

    def click(s):
        """Choose the visible control with the requested label."""
        page.get_by_text(s, exact=True).filter(visible=True).first.click(timeout=12000)

    def select(label, query):
        """Choose an option and allow Streamlit to refresh its dependent controls."""
        page.wait_for_timeout(450)
        box = page.get_by_role("combobox", name=label, exact=True)
        box.click()
        box.press_sequentially(query, delay=100)
        page.get_by_role("option").filter(has_text=query).first.click(timeout=6000)
        page.wait_for_timeout(350)

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(500)
        page.screenshot(path=dest / (name + ".png"))

    def timed(name, act, visible):
        """Measure elapsed browser time until the expected result appears."""
        start = perf_counter()
        act()
        expect(body).to_contain_text(visible, timeout=135000)
        check(visible)
        timings.append(dict(step=name, ms=round((perf_counter() - start) * 1000)))
        print(timings[-1])

    def enter(label, value):
        """Commit the new field value before checking the recalculation."""
        box = page.get_by_role("textbox", name=label, exact=True)
        box.fill(value)
        box.press("Tab")
        page.wait_for_timeout(550)

    confirm = "I reviewed the sources, limitations and assumptions."

    def export(code):
        """Confirm the review and check that both downloads describe the same case."""
        click(confirm)
        check("Download review JSON")

        def download(label):
            """Read the browser download so its contents can be checked."""
            with page.expect_download() as event:
                click(label)
            return event.value.path().read_text()

        obj = json.loads(download("Download review JSON"))
        assert obj["memo"] == download("Download memo") and obj["file"] == code
        assert not obj["approval"] and obj["confirmed"]
        return obj

    try:
        check("1.248×")
        study = Path("reports/reliability")
        expected = json.loads((study / "release.json").read_text())["predictions"]
        docs = []
        codes = ["SSIA", "CMNP", "WTON", "SRAJ", "PTPP"] + [
            c for c in expected if c not in ("SSIA", "CMNP", "WTON", "SRAJ", "PTPP")
        ]
        for code in codes:
            t = perf_counter()
            select("Review file", code)
            check(code + " · Financial statements")
            check("Next · Financials")
            records = expected[code]["candidate"]
            check(f"{len(records)} of 5 bank and lease categories located")
            elapsed = round(1000 * (perf_counter() - t))
            if code == "SSIA":
                shot("reliability")
            click("Next · Financials")
            check("Next · Terms")
            if code in ["SSIA", "WTON", "CMNP", "PTPP"]:
                click("Check bank and lease balances")
                if code == "SSIA":
                    check("197,752,259,907")
                    check("Source context")
                    shot("reliability-balances")
                if code == "WTON":
                    check("68,351,000,000")
                if code in ["CMNP", "PTPP"]:
                    check("Manual check")
                click("Check bank and lease balances")
            if code == "SSIA":
                click("Inspect maturity pages")
                check("Lexical · p. 150")
                timed(
                    "SSIA maturity rerank",
                    lambda: click("Compare maturity pages with MiniLM"),
                    "ms model time",
                )
                check("MiniLM blend · p. 150")
                shot("reliability-rank")
            click("Next · Terms")
            check("Next · Scenario")
            click("Next · Scenario")
            check("Next · Handoff")
            click("Next · Handoff")
            check(confirm)
            obj = export(code)
            assert obj["action"] == "request" and "Contract test withheld" in obj["memo"]
            debt = obj["filing"]["debt"]
            found = debt["coverage"]["found"]
            assert {k: (v["page"], v["value"]) for k, v in found.items()} == {
                k: (r[0], r[2]) for k, r in records.items()
            }
            assert debt["coverage"]["complete_schedule"] is False
            if code == "SSIA":
                assert (
                    150 in obj["maturity_ranking"]["pages"]
                    and not obj["maturity_ranking"]["binding"]
                )
            else:
                assert obj["maturity_ranking"] is None
            if len(found) < 5:
                assert "Do not assume zero" in obj["memo"]
            docs.append(
                dict(code=code, select_to_overview_ms=elapsed, returned=len(found), matched=True)
            )
            print(docs[-1], flush=True)
        click("AI evaluation")
        check("Can the reader handle new issuers?")
        check("Lexical + MiniLM")
        page.locator("[data-testid=stMain]").evaluate("e=>e.scrollTop=0")
        shot("reliability-metrics")
        click("Case review")
        check(confirm)
        click("Overview")
        check("Next · Financials")
        page.set_viewport_size(dict(width=390, height=844))
        page.wait_for_timeout(600)
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        click("Next · Financials")
        check("Next · Terms")
        detail = page.get_by_text("For payment capacity", exact=False).first
        if not detail.is_visible():
            click("Check bank and lease balances")
        expect(detail).to_be_visible()
        detail.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        page.screenshot(path=dest / "reliability-mobile.png")
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        assert not errors and len(docs) == 19
        (study / "browser.json").write_text(
            json.dumps(dict(files=docs, timing=timings, mobile_width=390, errors=errors), indent=2)
        )
        print("PASS")
    finally:
        page.screenshot(path=dest / "reliability-last.png")
        print(body.inner_text()[-425:])
        browser.close()
