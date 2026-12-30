"""Exercise the live source viewer, model, row isolation and downloaded audit record."""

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

    def run(key, expected):
        """Exercise a case and wait for its result before continuing."""
        if key != "F17":
            select("Facility question", key)
            expect(body).not_to_contain_text("· provisional", timeout=7500)
        start = perf_counter()
        click("Trace facility with Qwen")
        check(expected)
        timings.append(dict(question=key, ms=round(1000 * (perf_counter() - start))))
        print(timings[-1], flush=True)
        if key != "H08":
            check("Download evidence JSON")
            with page.expect_download(timeout=9000) as download:
                click("Download evidence JSON")
            evidence = json.loads(download.value.path().read_text())
            assert evidence["question"]["id"] == key and evidence["result"]["ms"] > 0
            return evidence["result"]["proposal"]

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.wait_for_timeout(450)
        page.screenshot(path=dest / (name + ".png"))

    try:
        click("Layout review")
        check("Trace facility with Qwen")
        r = run("F17", "DER ≤ 2.5×")
        assert r["bank"]["page"] == 62 and r["page"] == 63
        assert r["agreement"]["reference"] == "126/BMM/PK-KI/2023"
        check("Agreement reference")
        shot("layout")
        r = run("F13", "CR ≥ 1.5×")
        assert r["page"] == 100 and r["bank"]["page"] == 99
        r = run("B11", "DSCR ≥ 1.25×")
        assert r["year"]["text"] == "2025" and r["subject"]["text"] == "Entitas Anak"
        r = run("B25", "DSCR ≥ 1.25×")
        assert r["subject"]["text"].startswith("CTI")
        r = run("B27", "DSCR ≥ 1.10×")
        assert r["subject"]["text"].startswith("KPSG")
        shot("layout-merged")
        r = run("T07", "DER ≤ 2.5×")
        assert r["related"]["page"] == 97 and r["page"] == 98
        page.set_viewport_size(dict(width=390, height=844))
        shot("layout-small")
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.set_viewport_size(dict(width=1400, height=1024))
        run("H08", "Conflicting limits")
        check("Qwen skipped")
        expect(body).not_to_contain_text("Download evidence JSON")
        click("Table inspector")
        check("18 Desember 2038")
        check("70:30")
        shot("layout-grid")
        select("Subsidiary group", "Marga Sarana Jabar")
        check("Ratio fields withheld")
        expect(body).not_to_contain_text("18 Desember 2038")
        select("Source table", "104")
        check("No supported cell")
        check("225,000")
        click("AI evaluation")
        check("First layout + Qwen")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/layout/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS")
    except Exception:
        print(body.inner_text()[:1100], flush=True)
        shot("layout-error")
        raise
    finally:
        browser.close()
