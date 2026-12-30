"""Exercise the annual loan scenarios in a running workstation app with Chrome."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def review(browser, width):
    """Test input methods, first shortfall, draft changes and matching downloads."""
    phone = width < 600
    page = browser.new_page(
        viewport={"width": width, "height": 850}, has_touch=phone, is_mobile=phone
    )
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:8517/")
    page.set_default_timeout(12000)
    main = page.locator('[data-testid="stMain"]')

    def click(label):
        target = main.get_by_text(label, exact=True).filter(visible=True).first
        if phone:
            target.tap()
        else:
            target.click()

    def check(text):
        expect(main).to_contain_text(text)
        expect(page.locator('[data-testid="stException"]')).to_have_count(0)
        assert main.evaluate("e=>e.scrollWidth<=e.clientWidth+1")

    def download(label):
        with page.expect_download() as saved:
            click(label)
        return saved.value.path().read_text()

    click("Next · Financials")
    check("Repayment evidence")
    click("Next · Terms")
    check("Auto is selected")
    assert "E5" not in main.inner_text() and "E6" not in main.inner_text()
    click("Advanced settings")
    click("Check units and limits")
    check("Check units and limits is selected")
    click("Next · Scenario")
    check("Projected shortfall")
    entry = page.get_by_role("spinbutton")
    slider = page.get_by_role("slider")
    for label, value in [
        ("Reset to 0", 0),
        ("+25 bp", 25),
        ("+75 bp", 75),
        ("+100 bp", 100),
        ("Test limit (+48 bp)", 48),
    ]:
        click(label)
        check(f"9.00% → {9 + value / 100:.2f}%")
        expect(slider).to_have_value(str(value))
        expect(entry).to_have_value(str(value))
    check("At minimum")
    slider.press("ArrowRight")
    check("IDR 1.25 million short")
    expect(entry).to_have_value("49")
    if not phone:
        track = page.locator(
            "[data-testid=stSlider] [role=group] > [data-orientation=horizontal]"
        ).bounding_box()
        x, y = track["x"], track["y"] + track["height"] / 2
        page.mouse.move(x + track["width"] * 0.49, y)
        page.mouse.down()
        page.mouse.move(x + track["width"] * 0.25, y, steps=10)
        page.mouse.up()
        check("9.00% → 9.25%")
    entry.fill("1")
    entry.press("Enter")
    check("9.00% → 9.01%")
    expect(slider).to_have_value("1")
    click("Terms")
    check("Check units and limits is selected")
    click("Scenario")
    check("9.00% → 9.01%")
    click("+50 bp")
    check("IDR 2.50 million short")
    check("IDR 310.00 million")
    page.wait_for_timeout(350)
    folder = Path("results/portfolio")
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=folder / f"scenario-{width}.png")
    click("Next · Handoff")
    check("Scenario +50 bp")
    click("I reviewed the sources, limitations and assumptions.")
    check("Download memo")
    record = json.loads(download("Download review JSON"))
    assert record["memo"] == download("Download memo") and not record["approval"]
    assert record["reading_method"] == "E6" and record["synthetic"]["actual_mode"] == "rules"
    assert "9.00% to 9.50%" in record["memo"]
    click("Scenario")
    click("+25 bp")
    check("9.00% → 9.25%")
    click("Handoff")
    check("Scenario +25 bp")
    expect(main).not_to_contain_text("Download memo")
    if not phone:
        selector = page.get_by_role("combobox", name="Review file")

        def switch():
            selector.click()
            page.get_by_role("option").filter(has_text="MP-1").first.click()
            check("Keep current draft")

        switch()
        click("Keep current draft")
        check("Scenario +25 bp")
        switch()
        click("Discard draft and open MP-1")
        check("Escalate to analyst")
        expect(main).not_to_contain_text("Scenario +25 bp")
    assert not errors, errors
    page.close()
    print(f"PASS {width}px: precise input, saved reading, rate boundary, memo and reconfirmation")


if __name__ == "__main__":
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel="chrome", headless=True)
        try:
            for size in (1360, 390, 360):
                review(chrome, size)
        finally:
            chrome.close()
