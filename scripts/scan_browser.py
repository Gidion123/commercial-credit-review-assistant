"""Exercise live OCR, conditional and full VLM, manual holds and evidence isolation."""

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

    def run(key, expected, count):
        """Exercise a case and wait for its result before continuing."""
        start = perf_counter()
        click("Read both years")
        check("Download scan evidence")
        elapsed = round(1000 * (perf_counter() - start))
        with page.expect_download() as event:
            click("Download scan evidence")
        r = json.loads(event.value.path().read_text())
        assert (
            r["task"]["id"] == key and r["candidate"] == expected and len(r["readings"]) == count
        ), r
        assert r["status"] == ("manual_check" if expected else "held")
        if count == 3:
            assert r["readings"][2]["reader"] == "Qwen3-VL"
        timings.append(
            dict(
                key=key,
                mode=r["mode"],
                readers=count,
                status=r["status"],
                ms=elapsed,
                cold=r["readings"][-1].get("cold"),
            )
        )
        print(timings[-1], flush=True)

    def crossfoot(status):
        """Check that the displayed values reconcile to their reported total."""
        click("Check a subtotal across rows")
        click("Verify subtotal")
        check("Download subtotal evidence")
        with page.expect_download() as event:
            click("Download subtotal evidence")
        payload = json.loads(event.value.path().read_text())
        assert payload["check"]["status"] == status
        if status == "held":
            assert payload["check"]["missing"] == ["PWK-03"]
        else:
            assert all(float(g) == 0 for g in payload["check"]["gaps"])
        print("Subtotal", status, flush=True)
        click("Check a subtotal across rows")

    def clear():
        """Check that stale scan evidence is no longer downloadable."""
        expect(body).not_to_contain_text("Download scan evidence")

    try:
        click("Document AI")
        click("Scan lab")
        check("Read both years")
        run("PWK-01", ["1948115437", "916133522"], 2)
        select("Statement row", "PWK-02")
        clear()
        run("PWK-02", ["12556312350", "10109668740"], 3)
        check("12.556.312.350")
        page.set_viewport_size(dict(width=1320, height=1250))
        page.evaluate("window.scrollTo(0,0)")
        shot("scan")
        select("Statement row", "PWK-03")
        clear()
        run("PWK-03", None, 2)
        check("Pair held")
        select("Statement row", "PWK-08")
        clear()
        run("PWK-08", None, 2)
        click("Compare all three readers")
        clear()
        run("PWK-08", None, 3)
        shot("scan-hold")
        crossfoot("held")
        select("Public report", "BOM")
        clear()
        select("Statement row", "BOM-03")
        run("BOM-03", ["-4229511815.33", "-2642144810.28"], 3)
        check("-4.229.511.815,33")
        page.set_viewport_size(dict(width=390, height=844))
        click("Inspect enlarged cells")
        shot("scan-mobile")
        assert body.evaluate("(b)=>b.scrollWidth<=window.innerWidth")
        page.set_viewport_size(dict(width=1400, height=1024))
        click("Compare all three readers")
        clear()
        crossfoot("balanced")
        select("Public report", "LAM")
        run("LAM-01", ["30554940825", "27242581986"], 3)
        click("AI evaluation")
        check("Can OCR preserve both years")
        click("Review desk")
        check("1.248×")
        assert not errors, errors
        Path("reports/scan/browser.json").write_text(json.dumps(timings, indent=2))
        print("PASS")
    except Exception:
        print(body.inner_text()[:1500], flush=True)
        shot("scan-failure")
        raise
    finally:
        browser.close()
