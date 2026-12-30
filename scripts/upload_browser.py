"""Exercise the real file chooser and validate both downloads from an unseen issuer."""

from pathlib import Path
from time import perf_counter
import argparse
import json
from hashlib import sha256

from playwright.sync_api import expect, sync_playwright


def run(page, args):
    """Review a fresh HOKI filing and check the missing cash-flow row against page 16."""
    folder = Path("results/intake")
    folder.mkdir(exist_ok=True, parents=True)
    page.goto(f"http://127.0.0.1:{args.port}/")
    main = page.locator("[data-testid=stMain]")
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))

    def click(label):
        main.get_by_text(label, exact=True).filter(visible=True).first.click(timeout=10000)

    def check(text, timeout=30000):
        expect(main).to_contain_text(text, timeout=timeout)
        expect(page.locator("[data-testid=stException]")).to_have_count(0)
        assert main.evaluate("e=>e.scrollWidth<=e.clientWidth+1")

    def shot(label):
        page.wait_for_timeout(450)
        main.evaluate("e=>e.scrollTop=0")
        page.wait_for_timeout(300)
        page.screenshot(path=folder / f"{label}-{args.width}.png")

    def enter(label, value):
        field = main.get_by_role("textbox", name=label, exact=True)
        field.fill(value)
        field.press("Tab")
        page.wait_for_timeout(400)

    def download(label):
        with page.expect_download() as event:
            click(label)
        return event.value.path().read_text()

    def upload(file):
        page.locator("input[type=file]").first.set_input_files(str(file))
        check(file.name)
        page.wait_for_timeout(600)
        click("Read statements")

    try:
        click("Upload PDF")
        check("Upload financial statements")
        shot("start")
        start = perf_counter()
        upload(args.pdf)
        check("Verify the source figures")
        elapsed = round(1000 * (perf_counter() - start))
        check("BUYUNG POETRA")
        check("Not extracted: Operating cash flow")
        print("Upload and display", elapsed, flush=True)
        shot("verify")
        if args.ocr:
            click("Inspect PDF pages and OCR")
            click("Read page with OCR")
            check("OCR suggestions only", 60000)
            click("Inspect PDF pages and OCR")
        enter("Operating cash flow · latest", "105951127931")
        enter("Operating cash flow · prior", "-65854436603")
        enter("Operating cash flow · page", "16")
        click("I checked the issuer, annual periods, units, figures and source pages.")
        click("Analyze verified figures")
        check("Financial analysis")
        check("Assets reconcile")
        check("Compliance withheld")
        if args.model:
            click("Prioritize findings with local Qwen")
            check("Qwen verified order", 140000)
        shot("analysis")
        click("Enter debt and cash assumptions")
        for label, value in [
            ("Total interest-bearing debt", "1000"),
            ("Unhedged floating debt", "500"),
            ("Principal due", "200"),
            ("Cash interest due", "50"),
            ("Cash available for debt service", "300"),
        ]:
            enter(label, value)
        click("+100 bp")
        check("1.176×")
        click("Review memo")
        check("Analyst comment")
        enter("Analyst comment", "Confirm reset date.")
        confirm = "I reviewed the sources, corrections and assumptions."
        click(confirm)
        check("Download memo")
        record = json.loads(download("Download review JSON"))
        assert record["memo"] == download("Download memo")
        assert record["sources"][0]["sha256"] == sha256(args.pdf.read_bytes()).hexdigest()
        assert record["verified"]["fields"]["cfo"]["origin"] == "manual"
        assert record["verified"]["fields"]["profit"]["values"][0] == "-34889975529"
        assert record["scenario"]["stressed_dscr"] == "1.176"
        assert not record["approval"] and record["contract_test"] is False
        enter("Analyst comment", "Updated forecast requested.")
        expect(main).not_to_contain_text("Download memo")
        click("Clear upload")
        click("Clear documents and draft")
        check("Upload financial statements")
        expect(main).not_to_contain_text("BUYUNG")
        assert not errors, errors
        print("PASS", args.width, flush=True)
    finally:
        print(main.inner_text()[-450:])
        page.screenshot(path=folder / "last.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="HOKI FY2025 test filing")
    parser.add_argument("--model", action="store_true")
    parser.add_argument("--ocr", action="store_true")
    parser.add_argument("--port", type=int, default=8517)
    parser.add_argument("--width", type=int, default=1380)
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        try:
            run(browser.new_page(viewport={"width": args.width, "height": 970}), args)
        finally:
            browser.close()
