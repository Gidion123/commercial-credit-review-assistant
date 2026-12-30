from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_financial_reports_to_review():
    source = Path(__file__).resolve().parents[1] / "apps/streamlit_app.py"
    app = AppTest.from_file(str(source), default_timeout=20)
    app.query_params["start"] = "research"
    app.run()

    def press(label):
        next(b for b in app.button if b.label == label).click().run()
        assert not app.exception

    assert app.metric[0].value == "45.2%"
    press("Next · Problem")
    assert "PT Bank CTBC Indonesia" in app.table[0].value["Lender"].tolist()
    press("Next · Review")
    assert [m.value for m in app.metric] == ["1.20×", "1.25×", "-0.05×"]
    assert "Escalate" in app.warning[0].value
    app.radio[0].set_value("MP-2").run()
    assert [m.value for m in app.metric] == ["1.20×", "1.10×", "+0.10×"]
    assert "Continue" in app.success[0].value
    press("Next · Results")
    assert [m.value for m in app.metric] == ["28/30", "25/30", "26/30"]
    press("Inspect AI evaluation")
    press("Portfolio research")
    press("Next · Problem")
    press("Next · Review")
    press("Review MP-1")
    assert app.selectbox[0].value == "MP-1"
