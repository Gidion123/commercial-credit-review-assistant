"""Time actual changes to the visible rate result on a warm Streamlit session."""

import json
from pathlib import Path
from time import perf_counter
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    try:
        page = browser.new_page(viewport=dict(width=1360, height=960))
        page.goto("http://127.0.0.1:8517")
        page.get_by_text("Scenario", exact=True).click()
        expect(page.get_by_text("Projected shortfall", exact=True)).to_be_visible()
        elapsed = []
        for i in range(30):
            bp, label = (
                ("Test limit (+48 bp)", "At minimum")
                if i % 2 == 0
                else ("+50 bp", "Projected shortfall")
            )
            btn = page.get_by_text(bp, exact=True)
            start = perf_counter()
            btn.click()
            expect(page.get_by_text(label, exact=True)).to_be_visible()
            elapsed.append(round(1000 * (perf_counter() - start), 2))
        result = dict(
            case="ND-1",
            metric="click to visible rate result",
            unit="ms",
            samples=len(elapsed),
            p50=sorted(elapsed)[14],
            p95=sorted(elapsed)[28],
            ms=elapsed,
        )
        Path("reports/workflow/latency.json").write_text(json.dumps(result, indent=2))
        print(result["p50"], result["p95"])
    finally:
        browser.close()
