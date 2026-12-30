from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_portfolio_walkthrough(monkeypatch):
    from apps import demo_view
    import sys

    demo_view = sys.modules.get("demo_view", demo_view)
    monkeypatch.setitem(sys.modules, "demo_view", demo_view)
    monkeypatch.setattr(demo_view, "PREVIEW", True)
    source = Path(__file__).resolve().parents[1] / "apps/streamlit_app.py"
    app = AppTest.from_file(str(source), default_timeout=20).run()

    def press(label):
        next(b for b in app.button if b.label == label).click().run()
        assert not app.exception

    for code in ("MP-1", "MP-2", "SC-1", "ND-1"):
        press("Business demo")
        press("Open " + code)
        assert app.selectbox[0].value == code
        assert not any("Qwen" in b.label or b.label == "Clause lab" for b in app.button)
        assert not app.get("download_button")
    press("Next · Financials")
    press("Next · Terms")
    assert not any("Qwen" in b.label for b in app.button)
    press("Next · Scenario")
    press("Next · Handoff")
    app.checkbox[0].check().run()
    assert len(app.get("download_button")) == 2
    press("Business demo")
    press("Open ND-1")
    assert not app.get("download_button")
