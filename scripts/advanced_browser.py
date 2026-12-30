"""Verify real scan OCR, statement holds, agreement identity and isolation in Chrome."""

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

    def run(key, expected):
        """Exercise a case and wait for its result before continuing."""
        start = perf_counter()
        click("Read statement pages" if key.isalpha() else "Check loan note with Qwen")
        check(expected)
        timings.append(dict(case=key, ms=round(1000 * (perf_counter() - start))))
        print(timings[-1], flush=True)

    def download():
        """Read the browser download so its contents can be checked."""
        with page.expect_download() as event:
            click("Download review evidence")
        return json.loads(event.value.path().read_text())

    try:
        click("Document AI")
        check("Read statement pages")
        run("MERK", "Indicative current ratio")
        check("2.547×")
        check("5 of 5 rows available")
        check("repeated OCR")
        page.set_viewport_size(dict(width=1280, height=1400))
        shot("statement")
        page.set_viewport_size(dict(width=1400, height=1024))
        r = download()
        assert (
            r["doc"] == "MERK"
            and r["identity"] == "balanced"
            and all(p["source"] == "Image only" for p in r["pages"])
        )
        assert r["evidence"]["EQ"]["values"] == ["612683025", "594011658"]
        select("Verify a statement row", "Total equity")
        click("Inspect predicted table columns")
        check("The two vertical outlines")
        page.get_by_text(
            "The two vertical outlines", exact=False
        ).first.scroll_into_view_if_needed()
        shot("predicted-columns")
        click("Inspect predicted table columns")
        check("Compare three OCR readings")
        click("Compare three OCR readings")
        check("612.683.025")
        page.set_viewport_size(dict(width=390, height=844))
        shot("statement-mobile")
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.set_viewport_size(dict(width=1400, height=1024))
        for code, expected in [
            ("TSPC", "Current ratio withheld"),
            ("OMRE", "Three reporting dates"),
            ("ERAA", "1.238×"),
        ]:
            select("Statement filing", code)
            expect(body).not_to_contain_text("Download review evidence")
            run(code, expected)
            expect(body).not_to_contain_text("2.547×")
            if code == "OMRE":
                expect(body).not_to_contain_text("Download review evidence")
            if code == "TSPC":
                assert not download()["ratios"]
        click("Loan notes")
        check("Check loan note with Qwen")
        run("D08", "WCO.KP/2830/KI/2024")
        check("DER ≤ 2.5×")
        shot("numbered-loan")
        r = download()["result"]
        assert (
            r["ms"] > 0
            and r["proposal"]["page"] == 43
            and r["proposal"]["facility"]["intro"]["page"] == 42
        )
        select("Credit note question", "D06")
        run("D06", "WCO.KP/2000/KI/2023")
        check("DER ≤ 3×")
        select("Credit note question", "D09")
        run("D09", "Review held")
        check("Qwen skipped")
        expect(body).not_to_contain_text("Download review evidence")
        click("AI evaluation")
        check("First locked test")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/advanced/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS")
    except Exception:
        print(body.inner_text()[:1250], flush=True)
        shot("advanced-failure")
        raise
    finally:
        browser.close()
