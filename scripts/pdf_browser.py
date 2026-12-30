"""Test real PDF evidence and real local inference against the running Streamlit app."""

from pathlib import Path
import json
from time import perf_counter
from playwright.sync_api import expect, sync_playwright

destination = Path(".local-pdfs/screens")
destination.mkdir(exist_ok=True, parents=True)
timings = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1420, "height": 1040})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(8000)
    page.goto("http://127.0.0.1:8517/")
    body = page.locator("body")

    def click(text):
        """Choose the visible control with the requested label."""
        page.get_by_text(text, exact=True).filter(visible=True).first.click()

    def check(s, timeout=10000):
        """Wait for the expected screen and fail on an application exception."""
        expect(body).to_contain_text(s, timeout=timeout)
        assert not page.locator('[data-testid="stException"]').count()

    def select(i, value):
        """Choose an option and allow Streamlit to refresh its dependent controls."""
        page.locator('[data-testid="stSelectbox"]').nth(i).locator('[role="combobox"]').click()
        page.get_by_role("option", name=value, exact=True).click()

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(500)
        page.screenshot(path=destination / (name + ".png"))

    def run(description, result):
        """Exercise a case and wait for its result before continuing."""
        check("Source extraction only")
        t = perf_counter()
        click("Verify disclosed term")
        check(result, 60000)
        timings.append(dict(test=description, visible_ms=round((perf_counter() - t) * 1000)))
        print(timings[-1], flush=True)

    try:
        click("PDF evidence")
        check("60 / 78")
        check("1.25×")
        run("S01 OCBC DSCR", "Reading matched")
        shot("source")
        click("Show full page")
        check("Reading matched")
        click("Show full page")
        select(1, "CTBC · Company")
        check("accounts of compliance differ")
        check("1.10×")
        expect(body).not_to_contain_text("Reading matched")
        select(2, "CR · Current ratio")
        check("No unique supported clause")
        expect(page.get_by_role("button", name="Verify disclosed term")).to_be_disabled()
        select(2, "DER · Debt to equity")
        check("2.50×")
        click("Advanced settings")
        click("Standard reading")
        run("S01 CTBC DER rejection", "Reading rejected")
        shot("rejected")
        click("Indonesian filing")
        run("S01 CTBC DER recovery", "Reading matched")
        select(0, "Jakarta Setiabudi Internasional · 2025-12-31")
        check("109 / 168")
        select(1, "OCBC · Wynncor Bali")
        check("mentions a waiver")
        run("S06 Wynncor DSCR", "Reading matched")
        shot("waiver")
        link = page.get_by_role("link", name="Open PDF · page 109")
        assert link.get_attribute("href").endswith("#page=109")
        with page.expect_download() as dl:
            click("Download evidence note")
        note = dl.value.path().read_text()
        assert (
            "Wynncor Bali" in note
            and "DSCR >= 1.1x" in note
            and "E7 matched" in note
            and "#page=109" in note
        )
        select(1, "OCBC · Medan Raya Perkasa")
        check("110 / 168")
        check("Adj DSCR")
        select(0, "Chitose Internasional · 2024-12-31")
        check("70 / 116")
        select(1, "BCA · Company")
        check("71 / 116")
        select(0, "Surya Pertiwi · 2025-12-31")
        check("91 / 135")
        select(1, "OCBC · SPN")
        check("93 / 135")
        select(0, "Itama Ranoraya · 2026-06-30")
        check("56 / 76")
        select(0, "Panca Budi Idaman · 2026-09-30")
        check("110 / 120")
        check("PPM and RMIP together")
        page.set_viewport_size({"width": 390, "height": 844})
        shot("mobile")
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.set_viewport_size({"width": 1420, "height": 1040})
        click("AI evaluation")
        check("Public PDF experiment")
        check("38 / 38")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/filings/browser.json").write_text(json.dumps(timings, indent=2))
        print(
            "PASS six filings, lender, waiver, unknown, PDF link, export, mobile and model checks"
        )
    except Exception:
        print(body.inner_text()[:1700])
        shot("error")
        raise
    finally:
        browser.close()
