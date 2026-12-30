"""Verify the source-to-screen flow on every registered filing using local Chrome."""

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

    def run(code, semantic=True):
        """Exercise a case and wait for its result before continuing."""
        start = perf_counter()
        click("Analyze full report")
        check("Download statement audit")
        elapsed = round(1000 * (perf_counter() - start))
        with page.expect_download() as event:
            click("Download statement audit")
        data = json.loads(event.value.path().read_text())
        assert data["code"] == code and data["review_only"]
        assert data["method"] == ("MiniLM + layout" if semantic else "Layout only")
        assert bool(data["semantic_ms"]) == semantic
        r = data["result"]
        gold = json.loads(Path("data/auto", data["source"]["split"] + "_gold.json").read_text())[
            code
        ]
        assert data["selected"] == sorted({v["page"] for v in gold["fields"].values()})
        assert all(r[k] == gold[k] for k in ["currency", "scale", "dates"])
        for name, expected in gold["fields"].items():
            assert all(r["fields"][name][k] == v for k, v in expected.items())
        if code in ["UNVR", "SMGR"]:
            check("Current ratio held for review")
            assert not r["ratios"]
            expect(body).not_to_contain_text("Indicative current ratio")
        else:
            check("Indicative current ratio")
            assert len(r["ratios"]) == 2
        timings.append(
            dict(
                code=code,
                ms=elapsed,
                model_ms=data["semantic_ms"],
                cold=data["cold"],
                method=data["method"],
                held=not r["ratios"],
            )
        )
        print(timings[-1], flush=True)

    try:
        click("Document AI")
        click("Full report")
        check("Analyze full report")
        page.set_viewport_size(dict(width=1340, height=1490))
        for code in [
            "ICBP",
            "KLBF",
            "BIRD",
            "SMGR",
            "MIKA",
            "UNVR",
            "AALI",
            "ISAT",
            "TOWR",
            "TPIA",
            "MYOR",
            "UNTR",
            "ITMG",
            "BSDE",
        ]:
            if code != "ICBP":
                select("Full report", code)
            expect(body).not_to_contain_text("Download statement audit")
            run(code)
            if code == "KLBF":
                check("2025-09-30")
                check("2024-12-31")
                shot("auto")
            if code == "BIRD":
                select("Inspect source row", "Current liabilities")
                check("Wrapped label")
                shot("auto-wrap")
            if code == "SMGR":
                select("Inspect source row", "Temporary syirkah funds")
                check("Additional funding category")
                shot("auto-hold")
            if code == "UNVR":
                check("lacks a consolidated heading")
            if code == "MYOR":
                shot("auto-offset")
            if code == "TPIA":
                check("USD · thousands")
                page.set_viewport_size(dict(width=390, height=844))
                shot("auto-mobile")
                assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
                page.set_viewport_size(dict(width=1340, height=1490))
        click("Use multilingual MiniLM")
        expect(body).not_to_contain_text("Download statement audit")
        run("BSDE", False)
        click("Page ranking and timing")
        check("Model inference 0 ms")
        click("AI evaluation")
        check("Can the reader find the statement on its own?")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/auto/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS")
    except Exception:
        print(body.inner_text()[:1650], flush=True)
        shot("auto-failure")
        raise
    finally:
        browser.close()
