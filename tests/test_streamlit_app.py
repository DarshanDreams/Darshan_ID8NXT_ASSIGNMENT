from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_streamlit_app_loads_sample_and_renders_results():
    app_path = Path(__file__).parents[1] / "app.py"
    app = AppTest.from_file(str(app_path)).run()
    assert not app.exception
    assert len(app.text_area) == 2

    app.button[0].click().run()
    assert app.text_area[0].value.startswith("Customers may return unopened items")
    assert app.text_area[1].value.startswith("Customers may return unopened items")

    app.form_submit_button[0].click().run()
    assert not app.exception
    assert len(app.metric) == 5
    assert any("CONTRADICTED" in item.value for item in app.markdown)
