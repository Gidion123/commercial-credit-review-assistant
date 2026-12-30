"""End-to-end tests against live local PDF, Tesseract and Qwen processes."""

import json
from pathlib import Path
from time import perf_counter
from playwright.sync_api import sync_playwright, expect

dest = Path(".local-pdfs/screens")
dest.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport=dict(width=1400, height=994))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8517")
    body = page.locator("body")
    timings = []

    def check(text):
        """Wait for the expected screen and fail on an application exception."""
        expect(body).to_contain_text(text, timeout=19000)
        assert not page.locator('[data-testid="stException"]').count()

    def click(text):
        """Choose the visible control with the requested label."""
        page.get_by_text(text, exact=True).filter(visible=True).first.click(timeout=9000)

    def select(value):
        """Choose an option and allow Streamlit to refresh its dependent controls."""
        label = "Issuer" if "·" not in value else "Borrower, lender and metric"
        box = page.get_by_role("combobox", name=label, exact=True)
        page.wait_for_timeout(400)
        box.scroll_into_view_if_needed()
        box.click()
        box.fill(value.split(" ·")[0])
        option = page.get_by_role("option", name=value, exact=True)
        if not option.is_visible():
            box.press("ArrowDown")
        option.click(timeout=6500)
        expect(box).to_have_value(value)
        check("Start with ZATA")
        expect(body).not_to_contain_text("Provisional evidence", timeout=5000)

    def run(case, expected, action="Check entity with Qwen"):
        """Exercise a case and wait for its result before continuing."""
        t = perf_counter()
        click(action)
        check(expected)
        timings.append(dict(case=case, ms=round(1000 * (perf_counter() - t))))
        print(timings[-1], flush=True)

    def shot(s):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(400)
        page.screenshot(path=dest / (s + ".png"))

    try:
        click("Entity check")
        check("Start with ZATA")
        run("BZM", "ZATA · PDF page 51")
        check("≤ 1.5×")
        shot("entity")
        click("Compare page image with OCR and Qwen")
        run("BZM OCR", "OCR and native text agree", "Read pixels with OCR")
        assert "equity" in page.get_by_label("OCR transcript", exact=True).input_value().lower()
        click("Compare page image with OCR and Qwen")
        select("D13 · BDM · OCBC · DER")
        run("BDM", "ZATA · PDF page 56")
        check("≤ 2.5×")
        select("BRPT")
        select("H08 · GTA · OCBC · DSCR")
        run("Conflict", "Conflicting directions or limits")
        check("Qwen skipped by scope checks")
        shot("conflicting")
        select("GJTL")
        select("F05 · Company · BCA · CR")
        run("Syndication", "A syndicated facility")
        select("FAST")
        select("F26 · Subsidiary · Mandiri · DER")
        run("Subsidiary", "FAST · PDF page 84")
        check("≤ 4×")
        page.set_viewport_size({"width": 390, "height": 844})
        shot("entity-small")
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.set_viewport_size({"width": 1400, "height": 994})
        select("F28 · Subsidiary · Mandiri · Quick ratio")
        run("Missing metric", "No supported phrase")
        click("AI evaluation")
        check("Second issuer test")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/scope/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS local borrower, lender, OCR, bilingual conflict, abstention and mobile checks")
    except Exception:
        print(body.inner_text()[:1400], flush=True)
        shot("scope-error")
        raise
    finally:
        browser.close()
