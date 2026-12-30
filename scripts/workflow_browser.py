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
        discard = page.get_by_role("button", name="Discard draft and open " + query)
        if discard.is_visible():
            discard.click()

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
        shot("workflow")
        click("Handoff")
        check("Visit these sections")
        click("Overview")
        click("Next · Financials")
        check("Repayment evidence")
        click("Next · Terms")
        check("Which term applies?")
        timed("ND-1 local Qwen", lambda: click("Verify signed term"), "Signed term verified")
        click("Next · Scenario")
        check("Projected shortfall")
        click("Test limit (+48 bp)")
        check("At minimum")
        click("Next · Handoff")
        check(confirm)
        enter("Analyst comment", "Verify next reset.")
        a = export("ND-1")
        assert (
            a["synthetic"]["result"]["projected"] == "1.25" and a["comment"] == "Verify next reset."
        )
        click("Scenario")
        click("+50 bp")
        check("Projected shortfall")
        click("Handoff")
        check(confirm)
        expect(body).not_to_contain_text("Download review JSON")
        for code, expected in [
            ("MP-1", "Escalate to analyst"),
            ("MP-2", "Lake Bank · MP-2"),
            ("SC-1", "Entity mismatch"),
        ]:
            select("Review file", code)
            check(expected)
            click("Financials")
            check("Repayment evidence")
            click("Terms")
            check("Which term applies?")
            click("Scenario")
            check("Rate test withheld")
            click("Handoff")
            check(confirm)
            r = export(code)
            assert r["action"] == {"MP-1": "escalate", "MP-2": "continue", "SC-1": "request"}[code]
            assert not r["comment"] and "Verify next reset." not in r["memo"]
        timed("CTRA both readers", lambda: select("Review file", "CTRA"), "Evidence coverage")
        shot("workflow-public")
        click("Financials")
        check("Borrowings and maturities")
        click("Inspect source evidence")
        check("Open original page")
        shot("workflow-evidence")
        timed("CTRA Qwen", lambda: click("Prioritize findings with Qwen"), "Qwen · ")
        click("Terms")
        check("Rerank with MiniLM")
        timed("CTRA hybrid", lambda: click("Rerank with MiniLM"), "BM25 + MiniLM + cross-encoder")
        shot("workflow-terms")
        click("Scenario")
        check("Separate repayment assumptions")
        click("Handoff")
        check(confirm)
        r = export("CTRA")
        assert (
            r["ai"]["accepted"]
            and r["unverified_search"]["binding"] is False
            and r["action"] == "request"
        )
        timed("TLKM debt only", lambda: select("Review file", "TLKM"), "Evidence coverage")
        click("Financials")
        check("Financial comparison held")
        check("Next · Terms")
        click("Terms")
        check("Next · Scenario")
        click("Next · Scenario")
        check("375.04")
        enter("Interest-bearing debt", "100")
        enter("Unhedged floating debt", "500")
        check("Floating exposure exceeds debt")
        click("Handoff")
        check("Handoff blocked")
        click("Scenario")
        enter("Interest-bearing debt", "1000")
        enter("Scheduled principal", "200")
        enter("Cash interest due", "50")
        enter("Cash available for debt service", "300")
        check("1.176×")
        shot("workflow-stress")
        click("Handoff")
        check(confirm)
        r = export("TLKM")
        assert r["scenario"]["calculator"]["stressed_dscr"] == "1.176" and not r["ai"]
        timed("ULTJ no native rows", lambda: select("Review file", "ULTJ"), "Units unverified")
        click("Financials")
        timed(
            "ULTJ OCR page 5", lambda: click("Read page with Tesseract"), "OCR candidates excluded"
        )
        click("Terms")
        check("Rank 1 · PDF page 55")
        check("Next · Scenario")
        click("Scenario")
        check("Scenario withheld")
        click("Handoff")
        check(confirm)
        r = export("ULTJ")
        assert r["scenario"] is None and r["ocr_review_only"]["page"] == 5
        assert (
            r["ocr_review_only"]["rows"]
            and r["unverified_search"]["hits"]
            and not r["unverified_search"]["binding"]
        )
        select("Review file", "ND-1")
        check("1.248×")
        for name, marker in [
            ("Review desk", "Download review note"),
            ("Credit analysis", "Read statements"),
            ("Debt review", "Analyze debt"),
            ("PDF evidence", "Issuer and period"),
            ("Hybrid search", "Find a covenant across a filing"),
            ("Entity check", "Check the borrower before the ratio"),
            ("Layout review", "Trace a facility through the filing"),
            ("Document AI", "Reconcile two reporting periods"),
            ("Clause lab", "Test the extraction before trusting a ratio"),
            ("Portfolio research", "Why trading facilities?"),
            ("AI evaluation", "Can the reader distinguish debt from payments?"),
            ("Case review", "1.248×"),
        ]:
            click(name)
            check(marker)
            print(name, "OK")
        click("Financials")
        check("Repayment evidence")
        click("Debt review")
        check("Analyze debt")
        click("Case review")
        check("Repayment evidence")
        click("Overview")
        check("1.248×")
        page.set_viewport_size(dict(width=390, height=844))
        page.wait_for_timeout(650)
        page.screenshot(path=dest / "workflow-mobile.png", full_page=True)
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        click("Next · Financials")
        check("Repayment evidence")
        assert not errors, errors
        Path("reports/workflow/browser.json").write_text(
            json.dumps(
                dict(timings=timings, files=7, tools=11, mobile_width=390, errors=errors), indent=2
            )
        )
    finally:
        page.screenshot(path=dest / "workflow-last.png")
        print(body.inner_text()[-500:])
        browser.close()
