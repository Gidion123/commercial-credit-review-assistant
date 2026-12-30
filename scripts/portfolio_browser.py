"""Check the business walkthrough in Chrome on the workstation or demo container."""

import json
import argparse
from pathlib import Path
from time import perf_counter
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument("--container", action="store_true")
parser.add_argument("--filings", action="store_true")
parser.add_argument("--model", action="store_true")
args = parser.parse_args()
if args.container and args.model:
    parser.error("The container excludes local model weights.")
profile = "container" if args.container else "workstation"
dest = Path(".local-pdfs/screens") / profile
dest.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport=dict(width=1400, height=1024))
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8518" if args.container else "http://127.0.0.1:8517")
    body = page.locator("body")
    start = perf_counter()

    def check(s):
        """Wait for the expected screen and fail on an application exception."""
        expect(body).to_contain_text(s, timeout=17000)
        assert not page.locator('[data-testid="stException"]').count()

    def click(s):
        """Choose the visible control with the requested label."""
        page.get_by_text(s, exact=True).filter(visible=True).first.click(timeout=12000)

    def shot(name):
        """Save the current browser view as local test evidence."""
        page.mouse.move(1, 1)
        page.wait_for_timeout(600)
        print(name, flush=True)
        page.screenshot(path=dest / (name + ".png"))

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

    def launch(code, expected):
        """Start the named case from the business walkthrough."""
        click("Business demo")
        check("Open ND-1")
        if code == "ND-1":
            shot("01-start")
        click("Open " + code)
        check(expected)

    try:
        check("1.248×")
        if args.container:
            check("Deterministic calculations")
            expect(body).not_to_contain_text("Clause lab")
        launch("ND-1", "1.248×")
        shot("02-review")
        click("Handoff")
        check("Resume at Financials")
        click("Resume at Financials")
        check("Repayment evidence")
        shot("03-financial")
        click("Next · Terms")
        check("Which term applies?")
        if args.container:
            expect(body).not_to_contain_text("Verify signed term")
        if args.model:
            click("Verify signed term")
            expect(body).to_contain_text("Signed term verified", timeout=135000)
            check("Signed term verified")
        shot("04-terms")
        click("Next · Scenario")
        check("Projected shortfall")
        click("Test limit (+48 bp)")
        check("At minimum")
        shot("05-limit")
        click("+50 bp")
        check("Projected shortfall")
        shot("06-shock")
        click("Next · Handoff")
        check(confirm)
        receipt = export("ND-1")
        assert float(receipt["synthetic"]["result"]["projected_cash_margin"]) == -2.5
        shot("07-export")
        launch("MP-1", "Escalate to analyst")
        shot("08-delta")
        launch("MP-2", "Lake Bank · MP-2")
        check("Continue review")
        shot("09-lake")
        launch("SC-1", "Entity mismatch")
        shot("10-scope")
        if args.filings:
            launch("SSIA", "5 of 5 bank and lease categories located")
            click("Next · Financials")
            check("Next · Terms")
            click("Check bank and lease balances")
            check("197,752,259,907")
            shot("11-bank")
            click("Inspect maturity pages")
            check("Lexical · p. 150")
            shot("12-rank")
        click("AI evaluation")
        check("Can the reader distinguish debt from payments?")
        shot("13-results")
        click("Business demo")
        check("Open SC-1")
        page.set_viewport_size(dict(width=390, height=844))
        page.wait_for_timeout(600)
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        click("Open SC-1")
        check("Entity mismatch")
        assert not errors, errors
        report = dict(
            profile=profile,
            qwen=args.model,
            synthetic_cases=4,
            public_cases=int(args.filings),
            paired_download=True,
            mobile_width=390,
            elapsed_s=round(perf_counter() - start, 2),
            errors=errors,
        )
        Path("results/portfolio").mkdir(parents=True, exist_ok=True)
        Path("results/portfolio", profile + ".json").write_text(json.dumps(report, indent=2) + "\n")
        print(report)
    finally:
        shot("last")
        print(body.inner_text()[-410:])
        browser.close()
