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
        label = ["Public filing", "Scope and metric", "Ranking method", "Evidence page"][i]
        box = page.get_by_role("combobox", name=label, exact=True)
        page.wait_for_timeout(450)
        box.scroll_into_view_if_needed()
        option = page.get_by_role("option", name=value, exact=True)
        for _ in range(3):
            box.click()
            page.wait_for_timeout(350)
            if option.is_visible():
                break
            box.press("Escape")
            page.wait_for_timeout(400)
        option.click()
        expect(box).to_have_value(value)
        page.wait_for_timeout(550)

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(500)
        page.screenshot(path=destination / (name + ".png"))

    def run(label, button, expected):
        """Exercise a case and wait for its result before continuing."""
        start = perf_counter()
        click(button)
        check(expected, 90000)
        timings.append(dict(test=label, visible_ms=round(1000 * (perf_counter() - start))))
        print(timings[-1], flush=True)

    try:
        click("Hybrid search")
        check("638 passages")
        run("BAJA first search", "Compare retrieval", "Open original PDF at page 38")
        check("Debt to equity ratio maksimal 3 kali")
        shot("hybrid")
        run("Qwen choose", "Read with Qwen", "Qwen · candidate")
        check("DER <= 3×")
        run("SmolLM2 choose", "Read with SmolLM2", "SmolLM2 · candidate")
        click("Generate JSON")
        run("Qwen JSON", "Read with Qwen", "Qwen · phrase match")
        run("SmolLM2 JSON", "Read with SmolLM2", "SmolLM2 · invalid")
        click("Page image and lightweight OCR")
        run("BAJA OCR", "Run lightweight OCR", "OCR transcript")
        assert "equity" in page.get_by_label("Recognized text").input_value().lower()
        click("Page image and lightweight OCR")
        page.get_by_text("Find a covenant across a filing").scroll_into_view_if_needed()
        page.wait_for_timeout(650)
        select(2, "Rerank")
        check("Evidence page")
        select(1, "R04 · OCBC · WAIVER")
        run("waiver", "Compare retrieval", "No numeric reader applies")
        select(0, "ZATA · Bersama Zatta Jaya")
        expect(page.get_by_role("combobox", name="Scope and metric")).to_have_value(
            "R29 · OCBC Company · DSCR"
        )
        select(1, "R31 · OCBC BZM · DER")
        run("ZATA ambiguity", "Compare retrieval", "Different limits found")
        check("Open original PDF at page 56")
        check("Maximum Debt to Equity Ratio (DER) 1,5x")
        shot("ambiguous")
        select(3, "Rank 2 · page 51")
        check("Open original PDF at page 51")
        select(1, "R29 · OCBC Company · DSCR")
        run("Repeated limits", "Compare retrieval", "The same limit appears")
        check("Open original PDF at page 52")
        select(3, "Rank 2 · page 49")
        check("Open original PDF at page 49")
        page.set_viewport_size({"width": 390, "height": 844})
        shot("small-hybrid")
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.set_viewport_size({"width": 1420, "height": 1040})
        click("AI evaluation")
        check("Joint match")
        check("0.896")
        assert not errors, errors
        Path("reports/hybrid/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS search, both readers, OCR, waiver, ambiguity, mobile and evaluation")
    except Exception:
        print(body.inner_text()[:1700])
        shot("hybrid-error")
        raise
    finally:
        browser.close()
