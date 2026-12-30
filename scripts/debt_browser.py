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
            click("Download debt evidence")
        return json.loads(event.value.path().read_text())

    def enter(label, value):
        """Commit the new field value before checking the recalculation."""
        box = page.get_by_role("textbox", name=label, exact=True)
        box.fill(value)
        box.press("Tab")
        page.wait_for_timeout(550)

    try:
        click("Debt review")
        check("Analyze debt")
        page.set_viewport_size(dict(width=1360, height=1180))
        refs = json.loads(Path("reports/debt/packaged.json").read_text())
        for code in sorted(refs, key=lambda c: (c != "TLKM", c)):
            if code != "TLKM":
                select("Debt filing", code)
            expect(body).not_to_contain_text("Download debt evidence")
            start = perf_counter()
            click("Analyze debt")
            check("Download debt evidence")
            ms = round((perf_counter() - start) * 1000)
            r = evidence()
            assert (
                r["code"] == code and r["review_only"] and not r["scenario"] and not r["comparison"]
            )
            assert r["report"] == refs[code]["context"] and r["details"] == refs[code]["details"]
            item = dict(code=code, ms=ms, extract_ms=r["ms"])
            timings.append(item)
            print(item, flush=True)
            if code == "TLKM":
                check("Floating loans represent")
                check("Reconciled carrying values")
                assert r["summary"]["bank"] == 48078 and r["bridge"]["total"] == 74911
                page.evaluate("window.scrollTo(0,0)")
                shot("debt")
                click("Trace amounts")
                select("Evidence row", "Floating-rate borrowing")
                check("PDF page 120")
                shot("debt-source")
                select("Evidence row", "long-term bank balance")
                check("PDF page 121")
                click("Rate stress")
                check("375.04")
                assert evidence()["scenario"]["estimates"]["dscr"] is None
                for label, num in [
                    ("Interest-bearing debt", "75000"),
                    ("Unhedged floating debt", "80000"),
                ]:
                    enter(label, num)
                check("Floating exposure exceeds debt")
                assert evidence()["scenario"] is None
                for label, num in [
                    ("Unhedged floating debt", "30000"),
                    ("Scheduled principal", "10000"),
                    ("Cash interest due", "5000"),
                    ("Cash available for debt service", "18000"),
                    ("Interest expense", "4500"),
                    ("Depreciation and amortization", "37000"),
                ]:
                    enter(label, num)
                check("1.176×")
                vals = evidence()["scenario"]["estimates"]
                assert (vals["dscr"], vals["increment"]) == ("1.200", "300")
                shot("debt-shock")
                click("Disclosure search")
                click("Compare with MiniLM")
                check("Local MiniLM")
                e = evidence()
                assert (
                    e["comparison"]["pages"][0]["page"] == 121
                    and e["scenario"]["estimates"] == vals
                )
                item["model_ms"] = e["comparison"]["model_ms"]
                click("Rate stress")
                check("1.176×")
                expect(page.get_by_role("textbox", name="Cash interest due")).to_have_value("5000")
            if code == "MAPA":
                click("Trace amounts")
                select("Evidence row", "Lease payments")
                check("PDF page 100")
                check("905,356")
                shot("debt-buckets")
            if code == "ULTJ":
                check("Manual review required")
                box = page.get_by_role("spinbutton", name="PDF page")
                box.fill("5")
                box.press("Tab")
                page.wait_for_timeout(550)
                click("Read with Tesseract")
                check("utang bank 1.622")
                assert not evidence()["report"]["fields"]
                shot("debt-ocr")
                page.set_viewport_size(dict(width=390, height=844))
                shot("debt-mobile")
                assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
                page.set_viewport_size(dict(width=1360, height=1180))
        click("AI evaluation")
        check("Can the reader distinguish debt from payments?")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/debt/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS")
    except Exception:
        print(body.inner_text()[:1200], flush=True)
        shot("debt-failure")
        raise
    finally:
        browser.close()
