"""Exercise public filings, scenario controls and live memo generation in Chrome."""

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
        expect(body).to_contain_text(s, timeout=65000)
        assert not page.locator('[data-testid="stException"]').count()

    def click(s):
        """Choose the visible control with the requested label."""
        page.get_by_text(s, exact=True).filter(visible=True).first.click(timeout=12000)

    def select(label, query):
        """Choose an option and allow Streamlit to refresh its dependent controls."""
        page.wait_for_timeout(450)
        box = page.get_by_role("combobox", name=label, exact=True)
        box.click()
        box.fill(query)
        page.get_by_role("option").filter(has_text=query).first.click(timeout=6000)
        page.wait_for_timeout(350)

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(500)
        page.screenshot(path=dest / (name + ".png"))

    def evidence():
        """Inspect the source evidence exposed by the application."""
        with page.expect_download() as event:
            click("Download credit evidence")
        return json.loads(event.value.path().read_text())

    def enter(label, value):
        """Commit the new field value before checking the recalculation."""
        box = page.get_by_role("textbox", name=label, exact=True)
        box.fill(value)
        box.press("Tab")
        page.wait_for_timeout(550)

    try:
        click("Credit analysis")
        check("Read statements")
        page.set_viewport_size(dict(width=1360, height=1220))
        for code in [
            "CTRA",
            "LPPF",
            "SIDO",
            "ASRI",
            "PTBA",
            "JPFA",
            "INDF",
            "ASII",
            "SCMA",
            "AMRT",
            "ROTI",
            "ACES",
        ]:
            if code != "CTRA":
                select("Annual filing", code)
            expect(body).not_to_contain_text("Download credit evidence")
            start = perf_counter()
            click("Read statements")
            check("Download credit evidence")
            elapsed = round(1000 * (perf_counter() - start))
            data = evidence()
            assert (
                data["code"] == code
                and data["review_only"]
                and not data["memo"]
                and not data["scenario"]
            )
            record = data["result"]
            ref = json.loads(
                Path("data/finance", data["source"]["split"] + "_gold.json").read_text()
            )[code]
            assert record["basis"] == ref["basis"]
            for k, r in ref["fields"].items():
                assert all(record["fields"][k][name] == v for name, v in r.items())
            entry = dict(
                code=code, ms=elapsed, extract_ms=data["ms"], state=data["checks"]["state"]
            )
            timings.append(entry)
            print(entry, flush=True)
            if code == "ASRI":
                check("Manual review required")
            if code == "CTRA":
                check("Profit rose while operating cash fell")
                shot("finance")
                click("Source rows")
                select("Trace a figure", "Operating cash flow")
                check("PDF page 14")
                shot("finance-source")
                click("Rate scenario")
                check("Hypothetical annual inputs")
                assert evidence()["scenario"]["estimates"]["dscr"] is None
                for label, num in [
                    ("Interest-bearing debt", "10000000"),
                    ("Unhedged floating debt", "11000000"),
                ]:
                    enter(label, num)
                check("Floating exposure exceeds debt")
                assert not evidence()["scenario"]
                for label, num in [
                    ("Unhedged floating debt", "8000000"),
                    ("Annual interest", "1000000"),
                    ("Scheduled principal", "2000000"),
                    ("Cash available for debt service", "3600000"),
                    ("Depreciation and amortization", "250000"),
                ]:
                    enter(label, num)
                check("1.169×")
                v = evidence()["scenario"]["estimates"]
                assert (
                    v["dscr"] == "1.200" and v["stressed_dscr"] == "1.169" and v["extra"] == "80000"
                )
                shot("finance-rate")
                click("Source rows")
                check("Trace a figure")
                assert evidence()["scenario"]["estimates"] == v
                click("Rate scenario")
                check("1.169×")
                expect(page.get_by_role("textbox", name="Annual interest")).to_have_value("1000000")
                click("Overview")
            if code in ("LPPF", "ACES"):
                click("Credit memo")
                click("Draft memo with Qwen")
                check("Download memo")
                with page.expect_download() as event:
                    click("Download memo")
                text = event.value.path().read_text()
                note = evidence()["memo"]
                assert (
                    text == note["text"]
                    and note["inference_ms"] > 0
                    and code in text
                    and "[p. " in text
                )
                entry.update(
                    memo_ms=note["elapsed_ms"],
                    cold=note["cold"],
                    accepted=note["accepted"],
                    adjusted=note.get("adjusted"),
                )
                shot("finance-memo-" + code)
                click("Overview")
            if code == "ROTI":
                page.set_viewport_size(dict(width=390, height=844))
                shot("finance-mobile")
                assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
                page.set_viewport_size(dict(width=1360, height=1220))
        click("AI evaluation")
        check("Can the reader connect earnings and cash?")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/finance/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS")
    except Exception:
        print(body.inner_text()[:1750], flush=True)
        shot("finance-failure")
        raise
    finally:
        browser.close()
